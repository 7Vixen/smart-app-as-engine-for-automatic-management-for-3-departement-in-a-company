"use client";

import { useState } from "react";
import { RequestForm } from "@/components/RequestForm";
import { ResultPanel } from "@/components/ResultPanel";
import { ComplianceResponse } from "@/lib/api";
import { Activity, ShieldCheck, Database, GitBranch } from "lucide-react";

export default function Home() {
  const [result, setResult] = useState<ComplianceResponse | null>(null);
  const [isProcessing, setIsProcessing] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const handleSubmitStart = () => {
    setIsProcessing(true);
    setError(null);
    setResult(null);
  };

  const handleSubmitSuccess = (data: ComplianceResponse) => {
    setResult(data);
    setIsProcessing(false);
  };

  const handleSubmitError = (errMsg: string) => {
    setError(errMsg);
    setIsProcessing(false);
  };

  return (
    <main className="min-h-screen relative overflow-hidden">
      {/* Subtle Background Gradient Orbs */}
      <div className="fixed inset-0 pointer-events-none" aria-hidden="true">
        <div className="absolute top-0 left-1/4 w-[600px] h-[600px] bg-[#4f7df5]/[0.04] rounded-full blur-[140px]" />
        <div className="absolute bottom-0 right-1/4 w-[500px] h-[500px] bg-[#8b5cf6]/[0.03] rounded-full blur-[120px]" />
      </div>

      {/* Top Navigation Bar */}
      <header className="relative z-10 border-b border-[#1a2035]/80">
        <div className="max-w-7xl mx-auto px-6 h-16 flex items-center justify-between">
          <div className="flex items-center gap-3">
            <div className="w-8 h-8 rounded-lg bg-gradient-to-br from-[#4f7df5] to-[#6366f1] flex items-center justify-center">
              <ShieldCheck className="w-4.5 h-4.5 text-white" />
            </div>
            <div>
              <h1 className="text-sm font-semibold text-[#f0f2f8] tracking-tight">
                RAG Compliance Engine
              </h1>
              <p className="text-[11px] text-[#4a5578] leading-none mt-0.5">
                Multi-Departmental Analysis
              </p>
            </div>
          </div>

          <div className="flex items-center gap-5">
            <div className="hidden md:flex items-center gap-4 text-[11px] text-[#4a5578]">
              <span className="flex items-center gap-1.5">
                <GitBranch className="w-3.5 h-3.5" />
                LangGraph
              </span>
              <span className="flex items-center gap-1.5">
                <Database className="w-3.5 h-3.5" />
                ChromaDB
              </span>
              <span className="flex items-center gap-1.5">
                <Activity className="w-3.5 h-3.5" />
                Qwen 3:8B
              </span>
            </div>
            <div className="badge bg-[#10b981]/10 text-[#10b981] border border-[#10b981]/20">
              v1.0
            </div>
          </div>
        </div>
      </header>

      {/* Hero Section */}
      <section className="relative z-10 pt-12 pb-8 px-6">
        <div className="max-w-7xl mx-auto text-center">
          <h2 className="text-3xl md:text-4xl font-bold tracking-tight text-[#f0f2f8] mb-3">
            Analyse de Conformité{" "}
            <span className="bg-gradient-to-r from-[#4f7df5] to-[#8b5cf6] bg-clip-text text-transparent">
              Intelligente
            </span>
          </h2>
          <p className="text-[#8892b0] text-base max-w-2xl mx-auto leading-relaxed">
            Décrivez votre demande en langage naturel. Le Smart Router identifie
            automatiquement le département concerné et analyse la conformité via
            un pipeline de 3 agents IA.
          </p>
        </div>
      </section>

      {/* Main Content — 2 Column Layout */}
      <section className="relative z-10 px-6 pb-16">
        <div className="max-w-7xl mx-auto">
          <div className={`grid gap-6 transition-all duration-500 ease-out ${
            result || isProcessing
              ? "grid-cols-1 lg:grid-cols-[1fr_1fr]"
              : "grid-cols-1 max-w-3xl mx-auto"
          }`}>
            {/* Left Column — Request Form */}
            <div className="animate-fade-in-up">
              <RequestForm
                onSubmitStart={handleSubmitStart}
                onSubmitSuccess={handleSubmitSuccess}
                onSubmitError={handleSubmitError}
                isProcessing={isProcessing}
              />

              {error && (
                <div className="mt-4 p-4 rounded-lg bg-[#ef4444]/5 border border-[#ef4444]/20 flex items-start gap-3">
                  <ShieldCheck className="w-4 h-4 text-[#ef4444] mt-0.5 flex-shrink-0" />
                  <p className="text-sm text-[#ef4444]/90">{error}</p>
                </div>
              )}
            </div>

            {/* Right Column — Results Panel */}
            {(result || isProcessing) && (
              <div className="animate-fade-in-up" style={{ animationDelay: "100ms" }}>
                <ResultPanel result={result} isProcessing={isProcessing} />
              </div>
            )}
          </div>
        </div>
      </section>
    </main>
  );
}
