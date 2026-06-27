"use client";

import { motion } from "framer-motion";
import { XCircle, Clock, ShieldAlert, ShieldCheck } from "lucide-react";
import dynamic from 'next/dynamic';
import { ComplianceResponse } from "../lib/api";
import { PipelineTrace } from "./PipelineTrace";

// Dynamic import for react-json-view to avoid SSR issues
const ReactJson = dynamic(() => import('react-json-view'), { ssr: false });

interface ResultPanelProps {
  result: ComplianceResponse | null;
  isProcessing: boolean;
}

export function ResultPanel({ result, isProcessing }: ResultPanelProps) {
  if (!result && !isProcessing) return null;

  const isCompliant = result?.pipeline_result?.rag_audit?.is_compliant;
  const isError = result?.pipeline_result?.error || result?.pipeline_trace?.some(t => t.status === 'error');

  return (
    <div className="flex flex-col h-full card-surface overflow-hidden">
      {/* Header */}
      <div className="p-5 border-b border-[#1a2035] bg-[#0c1018]/50 flex justify-between items-start sm:items-center flex-col sm:flex-row gap-4">
        <div>
          <h2 className="text-lg font-semibold text-[#f0f2f8] flex items-center tracking-tight">
            Résultat de l'analyse
            {isProcessing && <Clock className="w-4 h-4 ml-2 text-[#4f7df5] animate-spin" />}
          </h2>
          {result && (
            <p className="text-[11px] text-[#4a5578] mt-1 font-medium">
              TRAITÉ EN {result.processing_time_ms}MS PAR LE PIPELINE {result.router_result.detected_department.toUpperCase()}
            </p>
          )}
        </div>
        
        {/* Compliance Badge */}
        {result && !isProcessing && (
          <motion.div
            initial={{ scale: 0.9, opacity: 0 }}
            animate={{ scale: 1, opacity: 1 }}
            className={`flex items-center px-3 py-1.5 rounded text-[11px] font-bold tracking-wider ${
              isError ? "bg-[#ef4444]/10 text-[#ef4444] border border-[#ef4444]/20" :
              isCompliant ? "bg-[#10b981]/10 text-[#10b981] border border-[#10b981]/20" : 
              "bg-[#f59e0b]/10 text-[#f59e0b] border border-[#f59e0b]/20"
            }`}
          >
            {isError ? (
               <><XCircle className="w-3.5 h-3.5 mr-1.5" /> ERREUR PIPELINE</>
            ) : isCompliant ? (
              <><ShieldCheck className="w-3.5 h-3.5 mr-1.5" /> COMPLIANT</>
            ) : (
              <><ShieldAlert className="w-3.5 h-3.5 mr-1.5" /> NON-COMPLIANT</>
            )}
          </motion.div>
        )}
      </div>

      <div className="flex-1 p-5 overflow-y-auto custom-scrollbar flex flex-col gap-6">
        {/* Pipeline Trace - now compact */}
        <div>
          <h3 className="text-[10px] font-semibold text-[#4a5578] mb-3 uppercase tracking-widest">
            Trace d'exécution
          </h3>
          <div className="bg-[#0a0e18] rounded-lg p-4 border border-[#1a2035]">
            <PipelineTrace 
              trace={result?.pipeline_trace || []} 
              isProcessing={isProcessing} 
            />
          </div>
        </div>

        {/* JSON Result */}
        {result?.pipeline_result && (
          <motion.div
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            transition={{ delay: 0.1 }}
            className="flex-1 min-h-[300px]"
          >
            <h3 className="text-[10px] font-semibold text-[#4a5578] mb-3 uppercase tracking-widest flex items-center justify-between">
              Structure Extraite & Audit
              {(result.pipeline_errors?.length ?? 0) > 0 && (
                <span className="text-[#ef4444] normal-case tracking-normal font-medium bg-[#ef4444]/10 px-2 py-0.5 rounded">
                  {result.pipeline_errors?.length} error(s)
                </span>
              )}
            </h3>
            <div className="bg-[#0a0e18] rounded-lg overflow-hidden border border-[#1a2035] p-4 h-full">
              <ReactJson 
                src={result.pipeline_result} 
                theme="twilight"
                displayDataTypes={false}
                displayObjectSize={false}
                enableClipboard={true}
                collapsed={false}
                style={{ backgroundColor: 'transparent', fontSize: '12px' }}
              />
            </div>
          </motion.div>
        )}
      </div>
    </div>
  );
}
