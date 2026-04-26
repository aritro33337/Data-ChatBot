"use client";

import { useEffect, useState } from "react";
import { useChatStore } from "@/store/chatStore";
import { sendQuery, generateTitle } from "@/lib/api";
import Sidebar from "@/components/Sidebar";
import ChatWindow from "@/components/ChatWindow";
import InputBar from "@/components/InputBar";

export default function ChatApp() {
  const { addMessage, setTyping, isTyping, sessions, activeSessionId, updateSessionTitle } = useChatStore();

  const handleSendMessage = async (text: string) => {
    if (!text.trim() || isTyping) return;

    const activeSession = sessions.find((s) => s.id === activeSessionId);
    const isFirstMessage = !activeSession || activeSession.messages.length === 0;

    // 1. Add User Message
    addMessage("user", text.trim());
    setTyping(true);

    const latestActiveId = useChatStore.getState().activeSessionId;

    if (isFirstMessage && latestActiveId) {
      // Asynchronously fetch and update title
      generateTitle(text.trim()).then((title) => {
        useChatStore.getState().updateSessionTitle(latestActiveId, title);
      });
    }

    try {
      // 2. Fetch AI Response from backend
      const answer = await sendQuery(text.trim());

      // 3. Add AI Message
      addMessage("ai", answer);
    } catch (error: any) {
      addMessage(
        "ai",
        error.message ||
          "I'm sorry, I'm having trouble connecting to the server. Please check if the backend is running."
      );
    } finally {
      setTyping(false);
    }
  };

  return (
    <div className="flex h-screen w-full bg-[#0A0A0A] font-sans antialiased text-white selection:bg-blue-600/30">
      <Sidebar />
      <div className="flex flex-1 flex-col overflow-hidden relative">
        <ChatWindow onSendMessage={handleSendMessage} />
        <InputBar onSend={handleSendMessage} />
      </div>
    </div>
  );
}
