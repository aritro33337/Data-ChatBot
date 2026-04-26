"use client";

import { motion } from "framer-motion";

export default function TypingIndicator() {
  const dotVariants = {
    initial: { y: 0, opacity: 0.3 },
    animate: { y: -5, opacity: 1 },
  };

  const transition = {
    duration: 0.6,
    repeat: Infinity,
    repeatType: "reverse" as const,
    ease: "easeInOut" as const,
  };

  return (
    <div className="flex w-full items-start gap-4 p-4 text-gray-100">
      <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-sm bg-[#1E1E1E]">
        <span className="text-xl font-bold">✨</span>
      </div>

      <div className="flex items-center gap-1.5 rounded-2xl bg-[#1E1E1E] px-4 py-3">
        <motion.div
          className="h-2 w-2 rounded-full bg-gray-400"
          variants={dotVariants}
          initial="initial"
          animate="animate"
          transition={{ ...transition, delay: 0 }}
        />
        <motion.div
          className="h-2 w-2 rounded-full bg-gray-400"
          variants={dotVariants}
          initial="initial"
          animate="animate"
          transition={{ ...transition, delay: 0.2 }}
        />
        <motion.div
          className="h-2 w-2 rounded-full bg-gray-400"
          variants={dotVariants}
          initial="initial"
          animate="animate"
          transition={{ ...transition, delay: 0.4 }}
        />
      </div>
    </div>
  );
}
