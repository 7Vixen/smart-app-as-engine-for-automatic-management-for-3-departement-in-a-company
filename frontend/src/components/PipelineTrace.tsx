"use client";

import { motion } from "framer-motion";
import { CheckCircle2, Circle, XCircle, Clock, ArrowDown } from "lucide-react";
import { PipelineTrace as IPipelineTrace } from "../lib/api";

interface PipelineTraceProps {
  trace: IPipelineTrace[];
  isProcessing: boolean;
}

export function PipelineTrace({ trace, isProcessing }: PipelineTraceProps) {
  const steps = [
    { id: "Analyst", label: "Extraction", desc: "Identification des entités clés" },
    { id: "Auditor", label: "Vérification", desc: "Audit contre les politiques RAG" },
    { id: "Closer", label: "Structuration", desc: "Assemblage final JSON" }
  ];

  // Map backend agents to frontend steps
  const agentMap: Record<string, string> = {
    "HR_Analyst": "Analyst", "Finance_Analyst": "Analyst", "Ops_Analyst": "Analyst",
    "HR_Auditor": "Auditor", "Finance_Auditor": "Auditor", "Ops_Auditor": "Auditor",
    "HR_Closer": "Closer", "Finance_Closer": "Closer", "Ops_Closer": "Closer"
  };

  const getStepData = (stepId: string) => {
    const stepTrace = trace.find(t => agentMap[t.agent] === stepId);
    
    if (!stepTrace) {
      if (!isProcessing && trace.length > 0) return { status: "error" as const };
      if (!isProcessing && trace.length === 0) return { status: "pending" as const };
      return { status: "pending" as const };
    }
    
    return {
      status: stepTrace.status,
      duration: stepTrace.duration_ms,
      error: stepTrace.error_message
    };
  };

  return (
    <div className="flex flex-col space-y-0 relative pl-4">
      {/* Ligne verticale de connexion */}
      <div className="absolute left-[27px] top-4 bottom-8 w-0.5 bg-[#1a2035] rounded-full" />

      {steps.map((step, index) => {
        const { status, duration, error } = getStepData(step.id);
        const isActive = isProcessing && trace.length === index;

        return (
          <div key={step.id} className="relative flex items-start gap-4 pb-6 last:pb-2">
            {/* Icône de statut avec fond masquant la ligne de connexion */}
            <div className="relative z-10 bg-[#0a0e18] py-1">
              <motion.div
                initial={false}
                animate={{
                  scale: status === "success" ? [1, 1.1, 1] : 1,
                }}
                className={`w-6 h-6 rounded-full flex items-center justify-center ${
                  status === "success" ? "text-[#10b981]" : 
                  status === "error" ? "text-[#ef4444]" : 
                  isActive ? "text-[#4f7df5]" : "text-[#4a5578]"
                }`}
              >
                {status === "success" ? (
                  <CheckCircle2 className="w-5 h-5" />
                ) : status === "error" ? (
                  <XCircle className="w-5 h-5" />
                ) : isActive ? (
                  <Clock className="w-5 h-5 animate-pulse" />
                ) : (
                  <Circle className="w-5 h-5" />
                )}
              </motion.div>
            </div>
            
            <div className="flex-1 pt-1">
              <div className="flex justify-between items-center">
                <p className={`text-xs font-semibold ${
                  status === 'success' ? 'text-[#f0f2f8]' : 
                  isActive ? 'text-[#4f7df5]' : 'text-[#8892b0]'
                }`}>
                  {step.label}
                </p>
                {duration !== undefined && (
                  <span className="text-[10px] font-mono text-[#4a5578] bg-[#1a2035] px-1.5 py-0.5 rounded">
                    {duration}ms
                  </span>
                )}
              </div>
              
              <p className="text-[11px] text-[#4a5578] mt-0.5">
                {step.desc}
              </p>
              
              {error && (
                <p className="text-[10px] text-[#ef4444] mt-1 bg-[#ef4444]/10 p-1.5 rounded inline-block">
                  {error}
                </p>
              )}
            </div>
          </div>
        );
      })}
    </div>
  );
}
