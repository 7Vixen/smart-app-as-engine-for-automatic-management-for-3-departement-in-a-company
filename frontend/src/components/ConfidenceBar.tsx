"use client";

import { motion } from "framer-motion";

interface ConfidenceBarProps {
  confidence: number;
}

export function ConfidenceBar({ confidence }: ConfidenceBarProps) {
  // Déterminer la couleur en fonction du score
  let color = "bg-[#ef4444]"; // Red
  if (confidence >= 0.8) color = "bg-[#10b981]"; // Emerald
  else if (confidence >= 0.5) color = "bg-[#f59e0b]"; // Amber

  return (
    <div className="w-full bg-[#1a2035] rounded-full h-1 overflow-hidden">
      <motion.div
        className={`h-full ${color} shadow-[0_0_8px_currentColor]`}
        initial={{ width: 0 }}
        animate={{ width: `${confidence * 100}%` }}
        transition={{ duration: 0.6, ease: [0.16, 1, 0.3, 1] }} // smooth ease-out
      />
    </div>
  );
}
