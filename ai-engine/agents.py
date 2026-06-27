"""
agents.py — LangChain Agents (Qwen 3:8B + ChromaDB)
=============================================================
Rôle : Définit la classe de base et les 9 agents (Analyste, Auditeur, Closer)
pour les 3 départements (HR, Finance, Operations).
Chaque agent est une instance séparée avec son propre prompt et collection RAG.

IMPORTANT: Les agents sont créés paresseusement (lazy) pour éviter les crashes
au démarrage si Ollama n'est pas encore prêt.
"""

import os
import time
import json
import logging
from typing import Dict, Any, Optional

from langchain_ollama import ChatOllama
from langchain_chroma import Chroma
from langchain_core.prompts import ChatPromptTemplate

from database import CHROMA_PERSIST_DIR
from schemas import safe_extract_json, get_fallback

logger = logging.getLogger("ai-engine.agents")

# URL d'Ollama — utilise la variable d'environnement Docker
OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")

# =============================================================================
# BASE AGENT
# =============================================================================

class BaseAgent:
    """Classe de base pour tous les agents. Combine Qwen 3:8B et ChromaDB."""

    def __init__(self, collection_name: str, system_prompt: str, agent_name: str):
        self.agent_name = agent_name
        self.collection_name = collection_name
        self.system_prompt = system_prompt

        # Configuration stricte de Qwen 2.5:3B via Ollama (Excellent compromis VRAM/Intelligence)
        self.llm = ChatOllama(
            model="qwen2.5:3b",
            base_url=OLLAMA_BASE_URL,
            temperature=0.1,  # Faible pour des outputs structurés
            num_predict=1024,
            num_ctx=4096,
        )

        # Initialisation de la connexion ChromaDB pour cet agent
        # On utilise les embeddings par défaut de ChromaDB (all-MiniLM-L6-v2)
        # au lieu d'OllamaEmbeddings, car c'est plus fiable et rapide.
        self.vectorstore = Chroma(
            collection_name=collection_name,
            persist_directory=CHROMA_PERSIST_DIR
        )
        self.retriever = self.vectorstore.as_retriever(search_kwargs={"k": 3})

        # Template du prompt — on préfixe avec /nothink pour désactiver
        # le mode "thinking" de Qwen 3 qui pollue les réponses JSON
        self.prompt = ChatPromptTemplate.from_messages([
            ("system", system_prompt),
            ("human", "/nothink\n{input}")
        ])

    def format_docs(self, docs):
        return "\n\n".join(doc.page_content for doc in docs)

    def invoke(self, input_text: str, context_vars: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """Exécute l'agent avec RAG."""
        start_time = time.time()
        logger.info(f"[{self.agent_name}] Starting execution...")

        try:
            # 1. Retrieval
            docs = self.retriever.invoke(input_text)
            rag_context = self.format_docs(docs)

            # 2. Construction des variables du prompt
            prompt_vars = {"input": input_text, "rag_context": rag_context}
            if context_vars:
                prompt_vars.update(context_vars)

            # 3. Invocation du LLM
            chain = self.prompt | self.llm
            response = chain.invoke(prompt_vars)

            # 4. Extraction sécurisée du JSON
            raw_text = response.content
            # On utilise un fallback vide temporaire, le vrai fallback sera géré par le graph
            result = safe_extract_json(raw_text, fallback={})

            duration = int((time.time() - start_time) * 1000)
            logger.info(f"[{self.agent_name}] Execution successful in {duration}ms")

            return {
                "status": "success",
                "data": result,
                "duration_ms": duration,
                "raw_response": raw_text
            }

        except Exception as e:
            duration = int((time.time() - start_time) * 1000)
            logger.error(f"[{self.agent_name}] Execution failed: {str(e)}")
            return {
                "status": "error",
                "error_message": str(e),
                "duration_ms": duration
            }


# =============================================================================
# AGENT DEFINITIONS (CONFIG ONLY — pas d'instanciation au démarrage)
# =============================================================================

AGENT_CONFIGS = {
    "HR": {
        "analyst": {
            "agent_name": "HR_Analyst",
            "collection_name": "hr_analyst_docs",
            "system_prompt": """Tu es un Analyste RH expert. Voici ton contexte de référence:
{rag_context}

Extrais les entités de la demande. Réponds UNIQUEMENT avec un objet JSON strict.
Aucun texte avant ou après le JSON.

Format attendu:
{{"employee_name": "string ou Unknown", "event_type": "Leave|Onboarding|Offboarding|Unknown", "start_date": "YYYY-MM-DD ou null", "end_date": "YYYY-MM-DD ou null", "duration_days": "integer ou null", "notification_date": "YYYY-MM-DD ou null"}}"""
        },
        "auditor": {
            "agent_name": "HR_Auditor",
            "collection_name": "hr_auditor_policies",
            "system_prompt": """Tu es un Auditeur RH strict. Voici les politiques applicables:
{rag_context}

Voici les données extraites par l'analyste:
{analyst_output}

Règles de décision explicites:
- Si event_type = "Leave" : utiliser LEAVE_OK, LEAVE_EXCEEDED ou NOTICE_INSUFFICIENT. Ne JAMAIS utiliser OFFBOARDING.
- Si le délai entre notification et start_date est >= 14 jours, alors le préavis est respecté.

Détermine la conformité. Réponds UNIQUEMENT avec un objet JSON strict.
Aucun texte avant ou après le JSON.

Format attendu:
{{"is_compliant": true/false, "compliance_code": "LEAVE_OK|LEAVE_EXCEEDED|NOTICE_INSUFFICIENT|ONBOARDING_OK|ONBOARDING_DELAY|OFFBOARDING_OK|OFFBOARDING_NOTICE_MISSING", "justification": "string courte expliquant la décision"}}"""
        },
        "closer": {
            "agent_name": "HR_Closer",
            "collection_name": "hr_closer_templates",
            "system_prompt": """Tu es un générateur JSON RH. Assemble les résultats finaux.
Voici les instructions de formatage:
{rag_context}

Données analyste: {analyst_output}
Données auditeur: {auditor_output}

Règle absolue : Tu DOIS recopier EXACTEMENT les valeurs "is_compliant", "compliance_code", et "justification" depuis les Données auditeur dans la section "rag_audit". Ne les invente pas et ne les modifie pas.

Produis UNIQUEMENT le JSON final structuré, sans markdown, sans explication, sans texte avant ou après le JSON pur.
Calcul un confidence_score entre 0.0 et 1.0 en fonction de la clarté des données."""
        }
    },
    "Finance": {
        "analyst": {
            "agent_name": "Finance_Analyst",
            "collection_name": "finance_analyst_docs",
            "system_prompt": """Tu es un Analyste Finance expert. Voici ton contexte de référence:
{rag_context}

Extrais les entités de la demande. Réponds UNIQUEMENT avec un objet JSON strict.
Aucun texte avant ou après le JSON.

Format attendu:
{{"amount": 0.0, "currency": "string", "vendor": "string ou Unknown", "category": "Client Entertainment|Travel|Equipment|Software|Office Supplies|Training|Unknown", "business_justification": "string"}}"""
        },
        "auditor": {
            "agent_name": "Finance_Auditor",
            "collection_name": "finance_auditor_policies",
            "system_prompt": """Tu es un Auditeur Finance strict. Voici les politiques applicables:
{rag_context}

Voici les données extraites par l'analyste:
{analyst_output}

Détermine la conformité. Réponds UNIQUEMENT avec un objet JSON strict.
Aucun texte avant ou après le JSON.

Format attendu:
{{"is_compliant": true, "found_limit_cap": 0.0, "overage_amount": null, "policy_source_snippet": "extrait exact de la règle", "approval_required": false}}"""
        },
        "closer": {
            "agent_name": "Finance_Closer",
            "collection_name": "finance_closer_templates",
            "system_prompt": """Tu es un générateur JSON Finance. Assemble les résultats finaux.
Voici les instructions de formatage:
{rag_context}

Données analyste: {analyst_output}
Données auditeur: {auditor_output}

Produis UNIQUEMENT le JSON final structuré, sans markdown, sans explication, sans texte avant ou après le JSON pur.
Calcul un confidence_score entre 0.0 et 1.0 en fonction de la clarté des données."""
        }
    },
    "Operations": {
        "analyst": {
            "agent_name": "Ops_Analyst",
            "collection_name": "ops_analyst_docs",
            "system_prompt": """Tu es un Analyste Opérations expert. Voici ton contexte de référence:
{rag_context}

Extrais les entités de la demande. Réponds UNIQUEMENT avec un objet JSON strict.
Aucun texte avant ou après le JSON.

Format attendu:
{{"operational_assets": ["string"], "reservation_date": "YYYY-MM-DD ou null", "start_time": "HH:MM ou null", "duration": "string", "requester_name": "string", "urgency_tier": "Routine|Expedited|Critical"}}"""
        },
        "auditor": {
            "agent_name": "Ops_Auditor",
            "collection_name": "ops_auditor_policies",
            "system_prompt": """Tu es un Auditeur Opérations strict. Voici les politiques applicables:
{rag_context}

Voici les données extraites par l'analyste:
{analyst_output}

Détermine la conformité. Réponds UNIQUEMENT avec un objet JSON strict.
Aucun texte avant ou après le JSON.

Format attendu:
{{"is_compliant": true, "policy_justification": "string courte", "blocking_rules": ["string"]}}"""
        },
        "closer": {
            "agent_name": "Ops_Closer",
            "collection_name": "ops_closer_templates",
            "system_prompt": """Tu es un générateur JSON Operations. Assemble les résultats finaux.
Voici les instructions de formatage:
{rag_context}

Données analyste: {analyst_output}
Données auditeur: {auditor_output}

Produis UNIQUEMENT le JSON final structuré, sans markdown, sans explication, sans texte avant ou après le JSON pur.
Calcul un confidence_score entre 0.0 et 1.0 en fonction de la clarté des données."""
        }
    }
}


# =============================================================================
# LAZY AGENT REGISTRY — Les agents sont créés à la première utilisation
# =============================================================================

_agent_cache: Dict[str, Dict[str, BaseAgent]] = {}

def get_agents(department: str) -> Dict[str, BaseAgent]:
    """
    Retourne les agents pour un département donné.
    Les crée paresseusement à la première demande et les cache.
    Cela évite les crashes au démarrage si Ollama n'est pas prêt.
    """
    if department not in AGENT_CONFIGS:
        raise ValueError(f"Unknown department: {department}")

    if department not in _agent_cache:
        logger.info(f"Creating agents for department: {department}")
        configs = AGENT_CONFIGS[department]
        _agent_cache[department] = {
            role: BaseAgent(**config)
            for role, config in configs.items()
        }
        logger.info(f"Agents for {department} created successfully")

    return _agent_cache[department]


# Registre compatible avec l'ancien code (accès via AGENTS[dept])
# Mais maintenant c'est lazy via get_agents()
AGENTS = AGENT_CONFIGS  # Gardé pour référence, mais graphs.py utilise get_agents()
