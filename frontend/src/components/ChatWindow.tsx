"use client";

import { useEffect, useRef, useState } from "react";
import { useChatStore } from "@/store/chatStore";
import MessageBubble from "./MessageBubble";
import TypingIndicator from "./TypingIndicator";
import { ArrowDown } from "lucide-react";

const PROMPT_CARDS = [
  {
    title: "EXPLAIN DATA",
    description: "Help me understand these spreadsheet results.",
    prompt: "Can you explain the total revenue metric?",
  },
  {
    title: "WRITE A SUMMARY",
    description: "Summarize our recent marketing performance.",
    prompt: "Write a summary of the marketing performance.",
  },
];

export default function ChatWindow({
  onSendMessage,
}: {
  onSendMessage: (msg: string) => void;
}) {
  const { sessions, activeSessionId, isTyping } = useChatStore();
  const activeSession = sessions.find((s) => s.id === activeSessionId);
  const messages = activeSession?.messages || [];

  const scrollRef = useRef<HTMLDivElement>(null);
  const [showScrollButton, setShowScrollButton] = useState(false);

  // Auto-scroll logic
  const scrollToBottom = (behavior: "auto" | "smooth" = "smooth") => {
    if (scrollRef.current) {
      scrollRef.current.scrollTo({
        top: scrollRef.current.scrollHeight,
        behavior,
      });
    }
  };

  useEffect(() => {
    // Scroll smoothly when a new message or typing starts
    scrollToBottom("smooth");
  }, [messages.length, isTyping]);

  useEffect(() => {
    // Check if user scrolled up to show "Scroll to bottom" button
    const handleScroll = () => {
      if (!scrollRef.current) return;
      const { scrollTop, scrollHeight, clientHeight } = scrollRef.current;
      const distanceToBottom = scrollHeight - scrollTop - clientHeight;
      setShowScrollButton(distanceToBottom > 150);
    };

    const container = scrollRef.current;
    if (container) {
      container.addEventListener("scroll", handleScroll);
      return () => container.removeEventListener("scroll", handleScroll);
    }
  }, []);

  if (messages.length === 0) {
    return (
      <div className="flex flex-1 flex-col items-center justify-center p-4">
        <div className="flex items-center gap-2 mb-4">
           <div className="h-6 w-6 rounded-sm bg-[#1E1E1E] flex items-center justify-center">✨</div>
           <span className="text-xs font-semibold tracking-wider text-gray-500 uppercase">Data-ChatBot</span>
        </div>
        <h2 className="text-4xl md:text-5xl font-bold text-white mb-10 text-center tracking-tight">
          Hello, How can i help you today?
        </h2>
        <div className="flex flex-col sm:flex-row gap-4 w-full max-w-2xl px-4">
          {PROMPT_CARDS.map((card, idx) => (
            <button
              key={idx}
              onClick={() => onSendMessage(card.prompt)}
              className="flex-1 rounded-2xl bg-[#1A1A1A] p-5 text-left transition-colors hover:bg-[#252525] border border-white/5"
            >
              <h3 className="text-[11px] font-bold text-blue-400 uppercase tracking-widest mb-2">
                {card.title}
              </h3>
              <p className="text-sm text-gray-300 font-light">{card.description}</p>
            </button>
          ))}
        </div>
      </div>
    );
  }

  return (
    <div className="relative flex flex-1 flex-col overflow-hidden">
      <div
        ref={scrollRef}
        className="flex-1 overflow-y-auto w-full mx-auto max-w-3xl pt-8 pb-4 scroll-smooth"
      >
        <div className="flex flex-col gap-2">
          {messages.map((message) => (
            <MessageBubble key={message.id} message={message} />
          ))}
          {isTyping && (
             <div className="w-full px-4 md:px-0 flex justify-start">
                 <TypingIndicator />
             </div>
          )}
        </div>
      </div>

      {showScrollButton && (
        <button
          onClick={() => scrollToBottom("smooth")}
          className="absolute bottom-6 right-1/2 translate-x-1/2 md:translate-x-0 md:right-8 rounded-full bg-[#333333] p-2 text-white shadow-lg transition-transform hover:scale-110 border border-white/10"
        >
          <ArrowDown size={20} />
        </button>
      )}
    </div>
  );
}
