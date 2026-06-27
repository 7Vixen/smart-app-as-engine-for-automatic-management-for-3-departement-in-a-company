"use client";

import { motion } from "framer-motion";
import { CheckCircle2, AlertCircle, HelpCircle, Users, Wallet, Settings2 } from "lucide-react";

interface DepartmentBadgeProps {
  department: string;
  confidence: number;
  method: string;
}

export function DepartmentBadge({ department, confidence, method }: DepartmentBadgeProps) {
  const getIcon = () => {
    switch (department) {
      case "HR": return <Users className="w-3.5 h-3.5 mr-1.5" />;
      case "Finance": return <Wallet className="w-3.5 h-3.5 mr-1.5" />;
      case "Operations": return <Settings2 className="w-3.5 h-3.5 mr-1.5" />;
      default: return <HelpCircle className="w-3.5 h-3.5 mr-1.5" />;
    }
  };

  const isAmbiguous = department === "Ambiguous" || confidence < 0.5;

  return (
    <motion.div
      initial={{ opacity: 0, scale: 0.95 }}
      animate={{ opacity: 1, scale: 1 }}
      className={`inline-flex items-center px-2.5 py-1 rounded text-[11px] font-semibold tracking-wide border ${
        isAmbiguous
          ? "bg-[#f59e0b]/10 text-[#f59e0b] border-[#f59e0b]/20"
          : "bg-[#10b981]/10 text-[#10b981] border-[#10b981]/20 shadow-[0_0_10px_rgba(16,185,129,0.1)]"
      }`}
    >
      {getIcon()}
      <span className="uppercase">
        {isAmbiguous ? "Département ambigu" : department}
      </span>
      
      {!isAmbiguous && method !== 'override' && (
        <span className="ml-1.5 opacity-60 font-mono text-[10px]">
          ({Math.round(confidence * 100)}%)
        </span>
      )}
      
      {method === 'keywords' && !isAmbiguous && (
        <CheckCircle2 className="w-3 h-3 ml-1.5 opacity-60" />
      )}
      {isAmbiguous && (
        <AlertCircle className="w-3 h-3 ml-1.5 opacity-60" />
      )}
    </motion.div>
  );
}
