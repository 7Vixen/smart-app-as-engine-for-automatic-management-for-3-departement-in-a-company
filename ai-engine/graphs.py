"""
graphs.py — LangGraph Pipelines
=============================================================
Rôle  : Définit les graphes d'exécution séquentielle (Analyste -> Auditeur -> Closer)
pour chaque département. Gère l'état et les pauses (sleep) pour la VRAM.

IMPORTANT: Les graphes sont compilés paresseusement (lazy) pour éviter les crashes
au démarrage si les agents ne sont pas encore initialisés.
"""






import time
import json
import asyncio
import logging
from typing import Dict, Any

from langgraph.graph import StateGraph, END

from schemas import PipelineState, get_fallback, AgentTrace
from agents import get_agents, AGENT_CONFIGS

logger = logging.getLogger("ai-engine.graphs")

# =============================================================================
# HELPER FUNCTIONS
# =============================================================================

def format_json_str(data: Any) -> str:
    """Formatte proprement en JSON pour injecter dans le prompt."""
    if data is None:
        return "{}"
    return json.dumps(data, ensure_ascii=False, indent=2)

async def vram_sleep():
    """Stratégie VRAM 'One-at-a-Time': Pause pour stabiliser Ollama entre les appels."""
    await asyncio.sleep(0.5)

# =============================================================================
# GRAPH BUILDER
# =============================================================================

def build_department_graph(department: str) -> StateGraph:
    """
    Construit un graphe d'exécution pour un département spécifique.
    Le pipeline est strict: Analyste -> Auditeur -> Closer.
    Utilise get_agents() pour lazy-loading des agents.
    """
    if department not in AGENT_CONFIGS:
        raise ValueError(f"Unknown department: {department}")

    # -------------------------------------------------------------------------
    # NOEUDS DU GRAPHE
    # -------------------------------------------------------------------------

    async def analyst_node(state: PipelineState) -> PipelineState:
        dept_agents = get_agents(department)
        agent = dept_agents["analyst"]
        request_text = state.get("raw_request", "")

        result = agent.invoke(request_text)

        trace = AgentTrace(
            agent=agent.agent_name,
            status=result["status"],
            duration_ms=result.get("duration_ms", 0),
            error_message=result.get("error_message")
        )

        new_state = {"pipeline_trace": state.get("pipeline_trace", []) + [trace.model_dump()]}

        if result["status"] == "success" and result["data"]:
            new_state["analyst_output"] = result["data"]
        else:
            new_state["pipeline_errors"] = state.get("pipeline_errors", []) + [f"{agent.agent_name} failed: {result.get('error_message', 'No data extracted')}"]

        await vram_sleep()
        return new_state

    async def auditor_node(state: PipelineState) -> PipelineState:
        dept_agents = get_agents(department)
        agent = dept_agents["auditor"]
        request_text = state.get("raw_request", "")
        analyst_output = state.get("analyst_output")

        # S'il n'y a pas d'output analyste, l'auditeur ne peut pas faire un bon travail,
        # mais on l'invoque quand même avec des données vides pour maintenir le flux.
        context_vars = {
            "analyst_output": format_json_str(analyst_output)
        }

        result = agent.invoke(request_text, context_vars=context_vars)
        logger.info(f"--- RAW AUDITOR OUTPUT ---")
        logger.info(result.get("raw_response", ""))
        logger.info(f"--------------------------")

        trace = AgentTrace(
            agent=agent.agent_name,
            status=result["status"],
            duration_ms=result.get("duration_ms", 0),
            error_message=result.get("error_message")
        )

        new_state = {"pipeline_trace": state.get("pipeline_trace", []) + [trace.model_dump()]}

        if result["status"] == "success" and result["data"]:
            new_state["auditor_output"] = result["data"]
        else:
            new_state["pipeline_errors"] = state.get("pipeline_errors", []) + [f"{agent.agent_name} failed: {result.get('error_message', 'No data extracted')}"]

        await vram_sleep()
        return new_state

    async def closer_node(state: PipelineState) -> PipelineState:
        dept_agents = get_agents(department)
        agent = dept_agents["closer"]
        request_text = state.get("raw_request", "")

        context_vars = {
            "analyst_output": format_json_str(state.get("analyst_output")),
            "auditor_output": format_json_str(state.get("auditor_output"))
        }

        result = agent.invoke(request_text, context_vars=context_vars)

        trace = AgentTrace(
            agent=agent.agent_name,
            status=result["status"],
            duration_ms=result.get("duration_ms", 0),
            error_message=result.get("error_message")
        )

        new_state = {"pipeline_trace": state.get("pipeline_trace", []) + [trace.model_dump()]}

        if result["status"] == "success" and result["data"]:
            final_data = result["data"]
            # Vérifier si c'est un format de secours qu'on doit compléter
            if not final_data or "department" not in final_data or not final_data["department"]:
                logger.warning(f"[{agent.agent_name}] Returned incomplete data, using fallback structure but keeping extracted data.")
                fallback = get_fallback(department)
                # On essaie de merger
                if isinstance(final_data, dict):
                    fallback.update(final_data)
                final_data = fallback
            
            # Forcer le département pour être sûr
            if isinstance(final_data, dict):
                final_data["department"] = department

            new_state["final_output"] = final_data
            
            logger.info(f"--- DEBUG PIPELINE ---")
            logger.info(f"Analyst Output: {format_json_str(state.get('analyst_output'))}")
            logger.info(f"Auditor Output: {format_json_str(state.get('auditor_output'))}")
            logger.info(f"Closer Output: {format_json_str(final_data)}")
            logger.info(f"----------------------")

            # Essayer d'extraire le confidence score du rag_audit
            if "rag_audit" in final_data and isinstance(final_data["rag_audit"], dict):
                score = final_data["rag_audit"].get("confidence_score")
                if score is not None:
                    try:
                        new_state["confidence_score"] = float(score)
                    except (ValueError, TypeError):
                        pass
        else:
            new_state["pipeline_errors"] = state.get("pipeline_errors", []) + [f"{agent.agent_name} failed: {result.get('error_message', 'No data extracted')}"]
            new_state["final_output"] = get_fallback(department)

        return new_state

    # -------------------------------------------------------------------------
    # CONSTRUCTION DU GRAPHE
    # -------------------------------------------------------------------------

    workflow = StateGraph(PipelineState)

    workflow.add_node("analyst", analyst_node)
    workflow.add_node("auditor", auditor_node)
    workflow.add_node("closer", closer_node)

    workflow.set_entry_point("analyst")
    workflow.add_edge("analyst", "auditor")
    workflow.add_edge("auditor", "closer")
    workflow.add_edge("closer", END)

    return workflow.compile()


# =============================================================================
# LAZY REGISTRE DES GRAPHES — compilés à la première utilisation
# =============================================================================

_graph_cache: Dict[str, Any] = {}

def _get_graph(department: str):
    """Retourne le graphe compilé pour un département, le crée si nécessaire."""
    if department not in _graph_cache:
        logger.info(f"Building graph for department: {department}")
        _graph_cache[department] = build_department_graph(department)
        logger.info(f"Graph for {department} built successfully")
    return _graph_cache[department]


async def run_pipeline(department: str, state: PipelineState) -> PipelineState:
    """Exécute le pipeline pour un département donné avec un état initial."""
    if department not in AGENT_CONFIGS:
        raise ValueError(f"Unknown department graph: {department}")

    start_time = time.time()

    try:
        graph = _get_graph(department)

        # LangGraph invoke retourne l'état final
        final_state = await graph.ainvoke(state)

        # Mettre à jour le temps de traitement
        processing_time = int((time.time() - start_time) * 1000)
        final_state["processing_time_ms"] = processing_time

        return final_state
    except Exception as e:
        logger.error(f"Pipeline error for {department}: {str(e)}")
        # En cas de crash total du graphe, on retourne l'état avec le fallback
        state["pipeline_errors"] = state.get("pipeline_errors", []) + [f"Graph execution failed: {str(e)}"]
        state["final_output"] = get_fallback(department)
        state["processing_time_ms"] = int((time.time() - start_time) * 1000)
        return state
