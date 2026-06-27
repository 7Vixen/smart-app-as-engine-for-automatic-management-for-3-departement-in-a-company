"""
schemas.py — Pydantic Schemas + LangGraph State + Guardrails
=============================================================
Rôle : Définit toutes les structures de données utilisées dans le pipeline.
- Pydantic models pour validation des requêtes/réponses FastAPI
- TypedDict pour l'état LangGraph partagé entre agents
- safe_extract_json() pour extraction défensive du JSON LLM
- Fallbacks JSON par département en cas d'erreur pipeline
"""

import re
import json
from typing import Optional, Dict, Any, List, Literal
from pydantic import BaseModel, Field
from typing_extensions import TypedDict


# =============================================================================
# 1. PYDANTIC MODELS — Validation API
# =============================================================================

class ProcessRequest(BaseModel):
    """Requête interne depuis le NestJS Gateway vers FastAPI."""
    request_text: str = Field(..., min_length=1, max_length=5000, description="Texte de la demande utilisateur")
    department: Literal["HR", "Finance", "Operations"] = Field(..., description="Département cible")


class AgentTrace(BaseModel):
    """Trace d'exécution d'un agent dans le pipeline."""
    agent: str = Field(..., description="Nom de l'agent (Analyste, Auditeur, Closer)")
    status: Literal["success", "error", "skipped"] = Field(default="success")
    duration_ms: int = Field(default=0, description="Durée d'exécution en ms")
    error_message: Optional[str] = Field(default=None)


class ProcessResponse(BaseModel):
    """Réponse du pipeline vers le NestJS Gateway."""
    department: str
    pipeline_result: Dict[str, Any] = Field(default_factory=dict)
    processing_time_ms: int = Field(default=0)
    pipeline_trace: List[AgentTrace] = Field(default_factory=list)
    pipeline_errors: List[str] = Field(default_factory=list)


class HealthResponse(BaseModel):
    """Réponse du health check."""
    status: str = "ok"
    service: str = "ai-engine"
    ollama_connected: bool = False
    chroma_collections: int = 0


# =============================================================================
# 2. LANGGRAPH STATE — État partagé entre agents
# =============================================================================

class PipelineState(TypedDict, total=False):
    """État LangGraph partagé séquentiellement entre les 3 agents."""
    # Inputs (toujours fournis)
    raw_request: str
    department: str              # "HR" | "Finance" | "Operations" — JAMAIS None
    detected_by_router: bool

    # Outputs inter-agents (initialisés à None)
    analyst_output: Optional[Dict[str, Any]]
    auditor_output: Optional[Dict[str, Any]]
    final_output: Optional[Dict[str, Any]]

    # Metadata
    confidence_score: float
    pipeline_errors: list        # Log des erreurs non-fatales
    processing_time_ms: int
    pipeline_trace: list         # Traces d'exécution des agents


def get_default_state(department: str, raw_request: str) -> PipelineState:
    """
    Initialise l'état avec tous les defaults — AUCUN champ ne peut être None.
    Appelé en début de chaque pipeline pour garantir un état propre.
    """
    return {
        "raw_request": raw_request or "",
        "department": department,
        "detected_by_router": False,
        "analyst_output": None,
        "auditor_output": None,
        "final_output": None,
        "confidence_score": 0.0,
        "pipeline_errors": [],
        "processing_time_ms": 0,
        "pipeline_trace": [],
    }


# =============================================================================
# 3. SAFE JSON EXTRACTOR — Guardrail défensif
# =============================================================================

def safe_extract_json(raw_text: Optional[str], fallback: Dict[str, Any]) -> Dict[str, Any]:
    """
    Extrait le JSON d'une réponse LLM de manière défensive.
    Gère : None, chaîne vide, markdown backticks, texte parasite avant/après,
    thinking tags de Qwen, trailing commas.
    """
    if not raw_text or not isinstance(raw_text, str):
        return fallback

    text = raw_text.strip()
    if not text:
        return fallback

    # Nettoyer les <think>...</think> tags de Qwen 3
    text = re.sub(r'<think>.*?</think>', '', text, flags=re.DOTALL).strip()

    # Stratégie 1 : Extraire depuis bloc ```json ... ```
    md_match = re.search(r'```(?:json)?\s*(\{.*?\})\s*```', text, re.DOTALL)
    if md_match:
        text = md_match.group(1)

    # Stratégie 2 : Extraire le premier {...} valide
    brace_match = re.search(r'\{.*\}', text, re.DOTALL)
    if brace_match:
        text = brace_match.group(0)
    else:
        return fallback

    # Stratégie 3 : Parser avec gestion d'erreur
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        pass

    # Stratégie 4 : Nettoyer les trailing commas et réessayer
    cleaned = re.sub(r',\s*([}\]])', r'\1', text)
    try:
        return json.loads(cleaned)
    except json.JSONDecodeError:
        pass

    # Stratégie 5 : Remplacer les single quotes par des double quotes
    single_q = text.replace("'", '"')
    try:
        return json.loads(single_q)
    except json.JSONDecodeError:
        return fallback


# =============================================================================
# 4. FALLBACKS JSON PAR DÉPARTEMENT
# =============================================================================

HR_FALLBACK: Dict[str, Any] = {
    "department": "HR",
    "workflow_trigger": "employee_lifecycle",
    "employee_name": "Unknown",
    "event_type": "Unknown",
    "timeline": {
        "start_date": None,
        "end_date": None,
        "duration_days": None,
        "notification_date": None,
    },
    "rag_audit": {
        "is_compliant": False,
        "compliance_code": "PIPELINE_ERROR",
        "justification": "Pipeline error — manual review required",
        "confidence_score": 0.0,
    },
}

FINANCE_FALLBACK: Dict[str, Any] = {
    "department": "Finance",
    "workflow_trigger": "expense_claim",
    "transaction": {
        "amount": 0.0,
        "currency": "USD",
        "vendor": "Unknown",
        "category": "Unknown",
        "business_justification": "Pipeline error",
    },
    "rag_audit": {
        "is_compliant": False,
        "found_limit_cap": 0.0,
        "overage_amount": None,
        "policy_source_snippet": "Pipeline error",
        "approval_required": True,
        "confidence_score": 0.0,
    },
}

OPS_FALLBACK: Dict[str, Any] = {
    "department": "Operations",
    "workflow_trigger": "facility_logistics",
    "operational_assets": [],
    "urgency_tier": "Routine",
    "rag_audit": {
        "is_compliant": False,
        "policy_justification": "Pipeline error",
        "blocking_rules": ["PIPELINE_ERROR"],
        "confidence_score": 0.0,
    },
}

DEPARTMENT_FALLBACKS: Dict[str, Dict[str, Any]] = {
    "HR": HR_FALLBACK,
    "Finance": FINANCE_FALLBACK,
    "Operations": OPS_FALLBACK,
}


def get_fallback(department: str) -> Dict[str, Any]:
    """Retourne le fallback JSON pour un département donné."""
    import copy
    return copy.deepcopy(DEPARTMENT_FALLBACKS.get(department, OPS_FALLBACK))
