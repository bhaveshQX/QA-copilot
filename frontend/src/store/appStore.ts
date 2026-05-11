import { create } from 'zustand';
import { Project, PipelineEvent } from '@/lib/types';

interface AppState {
  // Sidebar
  sidebarOpen: boolean;
  toggleSidebar: () => void;

  // Chat
  chatOpen: boolean;
  toggleChat: () => void;

  // Active project
  activeProject: Project | null;
  setActiveProject: (p: Project | null) => void;

  // Pipeline
  pipelineEvents: PipelineEvent[];
  addPipelineEvent: (e: PipelineEvent) => void;
  clearPipeline: () => void;
  pipelineRunning: boolean;
  setPipelineRunning: (v: boolean) => void;

  // Jira State
  jiraProjects: any[];
  setJiraProjects: (p: any[]) => void;
  selectedJiraProject: string;
  setSelectedJiraProject: (k: string) => void;
  jiraIssues: any[];
  setJiraIssues: (i: any[]) => void;
}

export const useAppStore = create<AppState>((set) => ({
  sidebarOpen: true,
  toggleSidebar: () => set((s) => ({ sidebarOpen: !s.sidebarOpen })),

  chatOpen: false,
  toggleChat: () => set((s) => ({ chatOpen: !s.chatOpen })),

  activeProject: null,
  setActiveProject: (p) => set({ activeProject: p }),

  pipelineEvents: [],
  addPipelineEvent: (e) => set((s) => {
    const existingIndex = s.pipelineEvents.findIndex(prev => prev.agent === e.agent);
    if (existingIndex > -1) {
      const newEvents = [...s.pipelineEvents];
      newEvents[existingIndex] = e;
      return { pipelineEvents: newEvents };
    }
    return { pipelineEvents: [...s.pipelineEvents, e] };
  }),
  clearPipeline: () => set({ pipelineEvents: [] }),
  pipelineRunning: false,
  setPipelineRunning: (v) => set({ pipelineRunning: v }),

  // Jira
  jiraProjects: [],
  setJiraProjects: (p) => set({ jiraProjects: p }),
  selectedJiraProject: '',
  setSelectedJiraProject: (k) => set({ selectedJiraProject: k }),
  jiraIssues: [],
  setJiraIssues: (i) => set({ jiraIssues: i }),
}));
