"use client";

import { useState, useEffect } from "react";
import { Send, Loader2, Edit2, Sparkles, AlertCircle } from "lucide-react";
import { DepartmentBadge } from "./DepartmentBadge";
import { ConfidenceBar } from "./ConfidenceBar";
import { detectDepartment, submitCompliance, RouterResult } from "../lib/api";

interface RequestFormProps {
  onSubmitStart: () => void;
  onSubmitSuccess: (data: any) => void;
  onSubmitError: (error: string) => void;
  isProcessing: boolean;
}

const DEMO_SCENARIOS = [
  { label: "RH Conforme", text: "Bonjour, je suis Ahmed Benali et je souhaite poser une demande de congé du 15 juillet au 2 août 2025. J'ai informé mon manager il y a 3 semaines." },
  { label: "Finance Limite", text: "J'ai dépensé 850$ pour un dîner client chez Le Grand Véfour avec notre client Airbus. Besoin de remboursement." },
  { label: "Ops Urgent", text: "URGENT : La salle de présentation B3 est nécessaire dans 1 heure pour accueillir le PDG d'un partenaire stratégique." },
];

export function RequestForm({ onSubmitStart, onSubmitSuccess, onSubmitError, isProcessing }: RequestFormProps) {
  const [text, setText] = useState("");
  const [routerResult, setRouterResult] = useState<RouterResult | null>(null);
  const [isDetecting, setIsDetecting] = useState(false);
  const [overrideDept, setOverrideDept] = useState<string | null>(null);

  // Debounce for auto-detection
  useEffect(() => {
    if (text.length < 10) {
      setRouterResult(null);
      return;
    }

    const timer = setTimeout(async () => {
      setIsDetecting(true);
      try {
        const result = await detectDepartment(text);
        setRouterResult(result);
      } catch (err) {
        console.error("Detection error:", err);
      } finally {
        setIsDetecting(false);
      }
    }, 500);

    return () => clearTimeout(timer);
  }, [text]);

  const handleSubmit = async () => {
    if (!text.trim() || isProcessing) return;
    
    onSubmitStart();
    try {
      const data = await submitCompliance(text, overrideDept);
      onSubmitSuccess(data);
    } catch (err: any) {
      onSubmitError(err.message || "An error occurred");
    }
  };

  const currentDept = overrideDept || routerResult?.detected_department;
  const isAmbiguous = currentDept === "Ambiguous" && !overrideDept;

  return (
    <div className="w-full space-y-6">
      <div className="card-surface-elevated overflow-hidden group">
        <div className="relative">
          <textarea
            value={text}
            onChange={(e) => setText(e.target.value)}
            disabled={isProcessing}
            placeholder="Décrivez votre demande en langage naturel (ex: Demande de congés du 12 au 15 juillet...)"
            className="w-full h-48 bg-transparent text-[#f0f2f8] p-6 focus:outline-none resize-none placeholder-[#4a5578] text-lg selection:bg-[#4f7df5]/30"
          />
          
          {/* Quick Suggestions */}
          {!text && (
            <div className="absolute bottom-6 left-6 right-6 flex flex-wrap gap-2 pointer-events-none opacity-60">
              {DEMO_SCENARIOS.map((scenario, idx) => (
                <button
                  key={idx}
                  onClick={(e) => {
                    e.preventDefault();
                    setText(scenario.text);
                  }}
                  className="pointer-events-auto text-[11px] font-medium px-3 py-1.5 rounded-full bg-[#1a2035] hover:bg-[#252e48] text-[#8892b0] hover:text-[#f0f2f8] border border-[#252e48] transition-colors flex items-center gap-1.5"
                >
                  <Sparkles className="w-3 h-3 text-[#4f7df5]" />
                  {scenario.label}
                </button>
              ))}
            </div>
          )}
        </div>
        
        {/* Smart Router Footer */}
        <div className="bg-[#0a0e18]/80 backdrop-blur border-t border-[#1a2035] p-4 flex flex-col sm:flex-row justify-between items-start sm:items-center gap-4">
          <div className="flex-1 w-full space-y-3">
            <div className="flex items-center gap-3 h-8">
              {isDetecting ? (
                <span className="text-sm text-[#8892b0] flex items-center animate-pulse">
                  <Loader2 className="w-4 h-4 mr-2 animate-spin text-[#4f7df5]" />
                  Analyse router en cours...
                </span>
              ) : routerResult ? (
                <div className="flex items-center gap-3">
                  <DepartmentBadge 
                    department={overrideDept || routerResult.detected_department} 
                    confidence={overrideDept ? 1 : routerResult.confidence}
                    method={overrideDept ? "override" : routerResult.method}
                  />
                  
                  {!overrideDept && (
                    <button 
                      onClick={() => setOverrideDept(routerResult.detected_department === 'HR' ? 'Finance' : 'HR')}
                      className="text-xs text-[#4a5578] hover:text-[#8892b0] flex items-center transition-colors bg-[#1a2035] hover:bg-[#252e48] px-2 py-1 rounded"
                    >
                      <Edit2 className="w-3 h-3 mr-1" /> Modifier
                    </button>
                  )}
                  {overrideDept && (
                    <button 
                      onClick={() => setOverrideDept(null)}
                      className="text-xs text-[#4f7df5] hover:text-[#6366f1] transition-colors flex items-center"
                    >
                      Annuler forçage
                    </button>
                  )}
                </div>
              ) : (
                <span className="text-sm text-[#4a5578] flex items-center gap-2">
                  <Sparkles className="w-4 h-4" /> Tapez votre demande pour activer le Smart Router...
                </span>
              )}
            </div>
            
            {routerResult && !overrideDept && (
              <div className="w-full max-w-[280px]">
                <ConfidenceBar confidence={routerResult.confidence} />
              </div>
            )}

            {isAmbiguous && routerResult?.alternatives && (
              <div className="flex gap-2 mt-2 bg-[#f59e0b]/10 border border-[#f59e0b]/20 p-2.5 rounded-lg">
                <AlertCircle className="w-4 h-4 text-[#f59e0b] mt-0.5" />
                <div>
                  <p className="text-[12px] text-[#f59e0b] mb-1">Ambiguité détectée. Veuillez préciser le département :</p>
                  <div className="flex gap-2">
                    {routerResult.alternatives.map(alt => (
                      <button
                        key={alt.department}
                        onClick={() => setOverrideDept(alt.department)}
                        className="text-[11px] font-medium px-2 py-1 bg-[#1a2035] hover:bg-[#252e48] rounded text-[#8892b0] hover:text-white transition-colors border border-[#252e48]"
                      >
                        Forcer {alt.department} ({Math.round(alt.score * 100)}%)
                      </button>
                    ))}
                  </div>
                </div>
              </div>
            )}
          </div>

          <button
            onClick={handleSubmit}
            disabled={isProcessing || !text.trim() || isAmbiguous}
            className={`flex items-center justify-center px-6 py-2.5 rounded-lg font-medium transition-all shadow-sm ${
              isProcessing || !text.trim() || isAmbiguous
                ? "bg-[#1a2035] text-[#4a5578] cursor-not-allowed border border-[#252e48]"
                : "bg-gradient-to-r from-[#4f7df5] to-[#6366f1] hover:from-[#3b66df] hover:to-[#4f52e2] text-white shadow-[#4f7df5]/25 border border-transparent"
            }`}
          >
            {isProcessing ? (
              <>
                <Loader2 className="w-4 h-4 mr-2 animate-spin" />
                Exécution...
              </>
            ) : (
              <>
                <Send className="w-4 h-4 mr-2" />
                Soumettre
              </>
            )}
          </button>
        </div>
      </div>
    </div>
  );
}
