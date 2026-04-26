"use client";

import { Message } from "@/store/chatStore";
import clsx from "clsx";

export default function MessageBubble({ message }: { message: Message }) {
  const isAI = message.role === "ai";

  return (
    <div
      className={clsx(
        "flex w-full px-4 py-4 md:px-0",
        isAI ? "justify-start" : "justify-end"
      )}
    >
      <div
        className={clsx(
          "flex max-w-[85%] items-start gap-4 md:max-w-[75%]",
          isAI ? "flex-row" : "flex-row-reverse"
        )}
      >
        {/* Avatar */}
        <div
          className={clsx(
            "flex h-8 w-8 shrink-0 items-center justify-center rounded-sm text-sm",
            isAI ? "bg-[#1E1E1E] text-white" : "bg-blue-600 text-white"
          )}
        >
          {isAI ? "✨" : "U"}
        </div>

        {/* Bubble */}
        <div
          className={clsx(
            "flex flex-col rounded-2xl px-5 py-3.5 text-sm leading-relaxed",
            isAI
              ? "bg-[#1E1E1E] text-gray-100 rounded-tl-sm font-light"
              : "bg-blue-600 text-white rounded-tr-sm"
          )}
        >
          {/* We simply output text lines. If there are newlines, we map them to br tags */}
          {message.content.split("\n").map((line, i) => (
            <span key={i}>
              {line}
              {i < message.content.split("\n").length - 1 && <br />}
            </span>
          ))}
        </div>
      </div>
    </div>
  );
}
