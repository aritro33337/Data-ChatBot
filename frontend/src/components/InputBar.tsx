"use client";

import { useState, KeyboardEvent, useRef, useEffect } from "react";
import { SendIcon } from "lucide-react";
import { useChatStore } from "@/store/chatStore";

export default function InputBar({ onSend }: { onSend: (text: string) => void }) {
  const [input, setInput] = useState("");
  const isTyping = useChatStore((state) => state.isTyping);
  const textareaRef = useRef<HTMLTextAreaElement>(null);

  // Auto-resize textarea
  useEffect(() => {
    if (textareaRef.current) {
      textareaRef.current.style.height = "auto";
      textareaRef.current.style.height = `${Math.min(
        textareaRef.current.scrollHeight,
        200
      )}px`;
    }
  }, [input]);

  const handleSend = () => {
    const trimmed = input.trim();
    if (!trimmed || isTyping) return;

    // Limit length mapping to security requirements
    const safeInput = trimmed.slice(0, 500);

    onSend(safeInput);
    setInput("");
    
    // Reset height manually
    if (textareaRef.current) {
      textareaRef.current.style.height = "auto";
    }
  };

  const handleKeyDown = (e: KeyboardEvent<HTMLTextAreaElement>) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      handleSend();
    }
  };

  return (
    <div className="flex w-full flex-col px-4 pb-4 md:px-8">
      <div className="relative flex w-full max-w-3xl items-end rounded-2xl bg-[#1E1E1E] p-1.5 focus-within:ring-1 focus-within:ring-white/20 mx-auto border border-white/5 shadow-xl">
        <textarea
          ref={textareaRef}
          value={input}
          onChange={(e) => setInput(e.target.value)}
          onKeyDown={handleKeyDown}
          placeholder="Message Data-ChatBot..."
          className="m-0 w-full resize-none border-0 bg-transparent py-[14px] pl-4 pr-12 text-sm text-white focus:ring-0 focus-visible:outline-none max-h-[200px]"
          rows={1}
          disabled={isTyping}
        />
        <button
          onClick={handleSend}
          disabled={!input.trim() || isTyping}
          className="absolute bottom-2.5 right-2 rounded-full bg-blue-600 p-2 text-white transition-colors hover:bg-blue-500 disabled:bg-[#333333] disabled:text-gray-500"
        >
          <SendIcon size={18} className="translate-x-[1px]" />
        </button>
      </div>
      <div className="mt-3 flex items-center justify-center gap-6 text-xs text-gray-500 font-medium tracking-wide">
        <span className="flex items-center gap-1.5">
          <ShieldIcon className="w-3.5 h-3.5" /> SECURE & PRIVATE
        </span>
        <span className="flex items-center gap-1.5">
          <ClockIcon className="w-3.5 h-3.5" /> CONVERSATION HISTORY
        </span>
      </div>
    </div>
  );
}

function ShieldIcon(props: React.ComponentProps<"svg">) {
  return (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" {...props}>
      <path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10" />
    </svg>
  );
}

function ClockIcon(props: React.ComponentProps<"svg">) {
  return (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" {...props}>
      <circle cx="12" cy="12" r="10" />
      <polyline points="12 6 12 12 16 14" />
    </svg>
  );
}
