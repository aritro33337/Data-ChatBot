import { create } from "zustand";

export interface Message {
  id: string;
  role: "user" | "ai";
  content: string;
  timestamp: number;
}

export interface ChatSession {
  id: string;
  title: string;
  messages: Message[];
  createdAt: number;
}

interface ChatState {
  sessions: ChatSession[];
  activeSessionId: string | null;
  isTyping: boolean;

  // Actions
  createNewSession: () => void;
  switchSession: (sessionId: string) => void;
  addMessage: (role: "user" | "ai", content: string) => void;
  updateSessionTitle: (sessionId: string, newTitle: string) => void;
  setTyping: (status: boolean) => void;
  deleteSession: (sessionId: string) => void;
}

export const useChatStore = create<ChatState>((set, get) => ({
  sessions: [],
  activeSessionId: null,
  isTyping: false,

  createNewSession: () => {
    const newSession: ChatSession = {
      id: crypto.randomUUID(),
      title: "New Chat",
      messages: [],
      createdAt: Date.now(),
    };

    set((state) => ({
      sessions: [newSession, ...state.sessions],
      activeSessionId: newSession.id,
    }));
  },

  switchSession: (sessionId) => {
    set({ activeSessionId: sessionId });
  },

  addMessage: (role, content) => {
    const state = get();
    // If no active session, create one first before adding message
    let activeId = state.activeSessionId;

    if (!activeId) {
      const newSession: ChatSession = {
        id: crypto.randomUUID(),
        title: "New Chat",
        messages: [],
        createdAt: Date.now(),
      };
      set({
        sessions: [newSession, ...state.sessions],
        activeSessionId: newSession.id,
      });
      activeId = newSession.id;
    }

    const newMessage: Message = {
      id: crypto.randomUUID(),
      role,
      content,
      timestamp: Date.now(),
    };

    set((state) => ({
      sessions: state.sessions.map((session) =>
        session.id === activeId
          ? { ...session, messages: [...session.messages, newMessage] }
          : session
      ),
    }));
  },

  updateSessionTitle: (sessionId, newTitle) => {
    set((state) => ({
      sessions: state.sessions.map((s) =>
        s.id === sessionId ? { ...s, title: newTitle } : s
      ),
    }));
  },

  setTyping: (status) => {
    set({ isTyping: status });
  },

  deleteSession: (sessionId) => {
    set((state) => {
      const remaining = state.sessions.filter((s) => s.id !== sessionId);
      return {
        sessions: remaining,
        activeSessionId:
          state.activeSessionId === sessionId
            ? remaining.length > 0
              ? remaining[0].id
              : null
            : state.activeSessionId,
      };
    });
  },
}));
