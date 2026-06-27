"""
main.py — FastAPI Application & Endpoints
=============================================================
Rôle : Point d'entrée de l'AI Engine.
Gère l'initialisation (ChromaDB) au démarrage, expose l'endpoint HTTP
pour le traitement par département, et inclut la configuration CORS.
"""

import os
import logging
from contextlib import asynccontextmanager

import httpx
from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
import uvicorn

from database import get_chroma_client, init_collections
from schemas import ProcessRequest, ProcessResponse, HealthResponse, get_default_state, get_fallback
from graphs import run_pipeline

# Configuration du logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger("ai-engine.main")

OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")


# =============================================================================
# LIFESPAN (Startup / Shutdown)
# =============================================================================

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Démarrage : Initialiser ChromaDB et les collections
    logger.info("Starting AI Engine...")
    try:
        client = get_chroma_client()
        init_collections(client)
        logger.info("ChromaDB initialization complete.")
    except Exception as e:
        logger.error(f"Failed to initialize ChromaDB: {e}")
        # On ne crashe pas l'app, mais on log l'erreur

    # Test de connectivité Ollama (non bloquant)
    try:
        async with httpx.AsyncClient(timeout=5.0) as client:
            resp = await client.get(f"{OLLAMA_BASE_URL}/api/tags")
            if resp.status_code == 200:
                models = resp.json().get("models", [])
                model_names = [m.get("name", "?") for m in models]
                logger.info(f"Ollama connected. Available models: {model_names}")
                if not any("qwen3" in m for m in model_names):
                    logger.warning("⚠️  qwen3:8b model NOT FOUND. Run: docker exec -it <ollama-container> ollama pull qwen3:8b")
            else:
                logger.warning(f"Ollama responded with status {resp.status_code}")
    except Exception as e:
        logger.warning(f"Ollama not reachable at startup ({OLLAMA_BASE_URL}): {e}")
        logger.warning("The AI engine will attempt to connect on first request.")

    yield

    # Arrêt
    logger.info("Shutting down AI Engine...")


# =============================================================================
# FASTAPI APP SETUP
# =============================================================================

app = FastAPI(
    title="Multi-Departmental RAG Engine",
    description="AI Engine interne basé sur LangGraph et Qwen 3:8B",
    version="1.0.0",
    lifespan=lifespan,
)

# CORS (Même si c'est interne, utile pour les tests directs)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# =============================================================================
# ENDPOINTS
# =============================================================================

@app.post("/internal/process", response_model=ProcessResponse)
async def process_request(req: ProcessRequest):
    """
    Traite une demande en langage naturel via le pipeline d'agents du département spécifié.
    (Analyste -> Auditeur -> Closer)
    """
    logger.info(f"Received request for department: {req.department}")
    logger.info(f"Text preview: {req.request_text[:80]}...")

    # 1. Initialiser l'état strict
    state = get_default_state(department=req.department, raw_request=req.request_text)

    try:
        # 2. Exécuter le pipeline
        final_state = await run_pipeline(req.department, state)

        # 3. Préparer la réponse
        final_output = final_state.get("final_output")
        if not final_output:
            final_output = get_fallback(req.department)
            final_state["pipeline_errors"].append("Pipeline returned None as final output.")

        response = ProcessResponse(
            department=req.department,
            pipeline_result=final_output,
            processing_time_ms=final_state.get("processing_time_ms", 0),
            pipeline_trace=final_state.get("pipeline_trace", []),
            pipeline_errors=final_state.get("pipeline_errors", []),
        )

        logger.info(f"Processing complete in {response.processing_time_ms}ms")
        return response

    except Exception as e:
        logger.error(f"Fatal error during processing: {str(e)}")
        # En cas de crash total inattendu, on renvoie un fallback proprement
        fallback_result = get_fallback(req.department)
        return ProcessResponse(
            department=req.department,
            pipeline_result=fallback_result,
            processing_time_ms=0,
            pipeline_trace=[],
            pipeline_errors=[f"Fatal API error: {str(e)}"]
        )


@app.get("/health", response_model=HealthResponse)
async def health_check():
    """Vérifie l'état de santé du service."""
    response = HealthResponse(status="ok", service="ai-engine")

    # Check ChromaDB
    try:
        client = get_chroma_client()
        collections = client.list_collections()
        response.chroma_collections = len(collections)
    except Exception as e:
        logger.warning(f"Health check: ChromaDB issue: {e}")

    # Check Ollama connectivity
    try:
        async with httpx.AsyncClient(timeout=3.0) as client:
            resp = await client.get(f"{OLLAMA_BASE_URL}/api/tags")
            if resp.status_code == 200:
                response.ollama_connected = True
    except Exception:
        pass

    return response


# =============================================================================
# ENTRY POINT
# =============================================================================

if __name__ == "__main__":
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
