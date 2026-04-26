"use client";

import { useChatStore } from "@/store/chatStore";
import { MessageSquare, Plus, Menu, X, Trash2 } from "lucide-react";
import { AnimatePresence, motion } from "framer-motion";
import * as React from "react";
import clsx from "clsx";

export default function Sidebar() {
  const [isOpen, setIsOpen] = React.useState(true);
  const { sessions, activeSessionId, switchSession, createNewSession, deleteSession } =
    useChatStore();

  return (
    <>
      <div
        className={clsx(
          "transition-all duration-300 ease-in-out h-full shrink-0 relative",
          isOpen ? "w-[260px]" : "w-0"
        )}
      >
        <div className="absolute top-4 -right-12 z-50">
           <button
             onClick={() => setIsOpen(!isOpen)}
             className="p-2 text-gray-400 hover:text-white transition-colors"
           >
             {isOpen ? <X size={20} /> : <Menu size={20} />}
           </button>
        </div>

        <div
          className={clsx(
            "flex h-full w-[260px] flex-col overflow-hidden bg-[#0A0A0A] border-r border-white/5",
            isOpen ? "opacity-100" : "opacity-0 invisible pointer-events-none"
          )}
        >
          {/* Header */}
          <div className="p-4 flex items-center justify-between">
            <div className="mt-1">
              <h1 className="font-semibold text-white tracking-tight leading-none text-[15px]">Data-ChatBot</h1>
              <p className="text-[10px] text-gray-500 font-semibold uppercase tracking-widest mt-1">AI Intelligence</p>
            </div>
          </div>

          <div className="p-3 pt-2">
            <button
              onClick={createNewSession}
              className="flex w-full items-center gap-3 rounded-full bg-[#1A1A1A] px-4 py-3 text-sm font-medium text-white transition-colors hover:bg-white/10"
            >
              <div className="bg-white rounded-full p-[2px] text-black"><Plus size={14} strokeWidth={3}/></div> New Chat
            </button>
          </div>

          {/* History */}
          <div className="flex-1 overflow-y-auto px-3 py-4">
            {sessions.length > 0 && (
              <p className="text-[11px] font-bold uppercase tracking-wider text-gray-500 mb-3 px-2">
                Recent Chats
              </p>
            )}
            <div className="space-y-1.5">
              {sessions.map((session) => (
                <div key={session.id} className="relative group flex items-center">
                  <button
                    onClick={() => switchSession(session.id)}
                    className={clsx(
                      "flex flex-1 items-center gap-3 rounded-lg px-3 py-2.5 text-sm transition-colors text-left",
                      activeSessionId === session.id
                        ? "bg-[#1E1E1E] text-white"
                        : "text-gray-400 hover:bg-[#1E1E1E] hover:text-white"
                    )}
                  >
                    <MessageSquare size={16} className="shrink-0" />
                    <span className="truncate">{session.title}</span>
                  </button>
                  <button 
                    onClick={() => deleteSession(session.id)}
                    className="absolute right-2 opacity-0 group-hover:opacity-100 p-1.5 text-gray-500 hover:text-red-400 transition-all"
                  >
                    <Trash2 size={14} />
                  </button>
                </div>
              ))}
            </div>
          </div>
        </div>
      </div>
    </>
  );
}
