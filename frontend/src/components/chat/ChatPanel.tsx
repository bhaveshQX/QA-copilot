'use client';
import { useState } from 'react';
import { useAppStore } from '@/store/appStore';
import { apiFetch } from '@/lib/api';

interface Message {
  id: string;
  role: 'user' | 'ai';
  content: string;
}

export default function ChatPanel() {
  const { chatOpen, toggleChat, activeProject } = useAppStore();
  const [messages, setMessages] = useState<Message[]>([
    { id: '1', role: 'ai', content: 'Hello! I\'m QA Copilot AI. I\'m connected to your backend and ready to assist.\n\nTry asking:\n• "Generate tests for a shopping cart"\n• "Debug this error: timeout at line 42"\n• "Explain how to improve coverage"' },
  ]);
  const [input, setInput] = useState('');
  const [loading, setLoading] = useState(false);

  const handleSend = async () => {
    if (!input.trim() || loading) return;
    const userMsg: Message = { id: Date.now().toString(), role: 'user', content: input };
    setMessages(prev => [...prev, userMsg]);
    const query = input;
    setInput('');
    setLoading(true);

    try {
      let aiResponse = '';
      const pid = activeProject?.id || '00000000-0000-0000-0000-000000000000';

      if (query.toLowerCase().includes('debug') || query.toLowerCase().includes('error') || query.toLowerCase().includes('fix')) {
        const res = await apiFetch('/ai/debug', {
          method: 'POST',
          body: JSON.stringify({
            project_id: pid,
            logs: query,
            error_message: query,
          }),
        });
        const d = res.debug;
        if (d) {
          aiResponse = `🔍 **Root Cause:** ${d.root_cause}\n\n**Category:** ${d.category}\n\n**Fix Suggestions:**\n${d.fix_suggestions?.map((f: any) => `• ${f.description}`).join('\n') || 'None'}`;
        } else {
          aiResponse = "I couldn't identify a clear root cause from that input. Could you provide more logs?";
        }
      } else {
        // Default to generation sync call
        const res = await apiFetch('/ai/generate-test-cases-sync', {
          method: 'POST',
          body: JSON.stringify({
            project_id: pid,
            requirement_text: query,
            max_cases: 3,
          }),
        });
        const tc = res.test_cases || [];
        aiResponse = tc.length > 0
          ? `🧪 I've generated ${tc.length} test cases for you:\n\n${tc.map((t: any) => `• **${t.title}** (${t.priority})`).join('\n')}\n\nView the full details in the **Generate Tests** tab.`
          : `I've processed your request, but no specific test cases were generated. Try being more specific about the feature!`;
      }

      setMessages(prev => [...prev, { id: (Date.now() + 1).toString(), role: 'ai', content: aiResponse }]);
    } catch (err) {
      setMessages(prev => [...prev, {
        id: (Date.now() + 1).toString(), role: 'ai',
        content: '⚠️ **Connection Error**: I am unable to reach the AI backend. Please ensure the FastAPI server is running on port 8000.',
      }]);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className={`chat-panel ${chatOpen ? 'open' : ''}`}>
      <div style={{
        padding: '16px 20px', borderBottom: '1px solid var(--border-primary)',
        display: 'flex', alignItems: 'center', justifyContent: 'space-between',
        background: 'rgba(0,0,0,0.2)',
      }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
          <div style={{
            width: 32, height: 32, borderRadius: '50%',
            background: 'linear-gradient(135deg, #8b5cf6, #06b6d4)',
            display: 'flex', alignItems: 'center', justifyContent: 'center', fontSize: 14,
          }}>🤖</div>
          <div>
            <div style={{ fontSize: 14, fontWeight: 700 }}>AI Assistant</div>
            <div style={{ fontSize: 11, color: 'var(--accent-emerald)', fontWeight: 600 }}>CONNECTED</div>
          </div>
        </div>
        <button className="btn btn-ghost btn-icon btn-sm" onClick={toggleChat}>✕</button>
      </div>

      <div className="chat-messages">
        {messages.map((msg) => (
          <div key={msg.id} style={{
            display: 'flex', gap: '10px',
            flexDirection: msg.role === 'user' ? 'row-reverse' : 'row',
          }}>
            <div style={{
              width: 28, height: 28, borderRadius: '50%', flexShrink: 0,
              background: msg.role === 'ai' ? 'linear-gradient(135deg, #8b5cf6, #06b6d4)' : 'var(--bg-tertiary)',
              display: 'flex', alignItems: 'center', justifyContent: 'center', fontSize: 12,
            }}>
              {msg.role === 'ai' ? '🤖' : '👤'}
            </div>
            <div className={`chat-bubble ${msg.role}`} style={{ whiteSpace: 'pre-wrap' }}>{msg.content}</div>
          </div>
        ))}
        {loading && (
          <div style={{ display: 'flex', gap: '10px' }}>
            <div style={{
              width: 28, height: 28, borderRadius: '50%', flexShrink: 0,
              background: 'linear-gradient(135deg, #8b5cf6, #06b6d4)',
              display: 'flex', alignItems: 'center', justifyContent: 'center', fontSize: 12,
            }}>🤖</div>
            <div className="chat-bubble ai" style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
              <span className="spinner" style={{ width: 14, height: 14, borderWidth: 2 }} /> Thinking...
            </div>
          </div>
        )}
      </div>

      <div style={{
        padding: '16px 20px', borderTop: '1px solid var(--border-primary)',
        display: 'flex', gap: '8px', background: 'rgba(0,0,0,0.1)',
      }}>
        <input
          className="input"
          placeholder="Ask AI anything..."
          value={input}
          onChange={(e) => setInput(e.target.value)}
          onKeyDown={(e) => e.key === 'Enter' && handleSend()}
          disabled={loading}
          style={{ background: 'var(--bg-primary)' }}
        />
        <button className="btn btn-primary btn-sm" onClick={handleSend} disabled={loading || !input.trim()}>Send</button>
      </div>
    </div>
  );
}
