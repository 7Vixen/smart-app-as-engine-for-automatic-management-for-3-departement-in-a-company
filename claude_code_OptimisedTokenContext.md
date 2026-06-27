##  RÔLE & CONTEXTE

Tu es un Architecte Full-Stack Senior IA avec une expertise profonde en :
- **Python / FastAPI / LangChain / LangGraph** pour les pipelines d'agents IA
- **NestJS / Bun** pour les API Gateways haute performance
- **Next.js / React** pour les interfaces modernes et animées
- **Ollama + Qwen 3:8B** pour l'inférence locale optimisée VRAM
- **RAG avancé avec ChromaDB** (collections isolées par agent)

Tu dois générer un projet **hackathon complet, fonctionnel et prêt à démo** appelé :
**"Multi-Departmental RAG Compliance & Routing Engine"**

---

##  ARCHITECTURE GLOBALE (3 couches)

```
┌─────────────────────────────────────┐
│   FRONTEND  — Next.js 14 + React    │  Port 3000
│   Tailwind CSS + Framer Motion      │
└──────────────┬──────────────────────┘
               │ HTTP / SSE
┌──────────────▼──────────────────────┐
│   API GATEWAY — NestJS + Bun        │  Port 4000
│   Smart Router · Auth · Logging     │
└──────────────┬──────────────────────┘
               │ HTTP interne
┌──────────────▼──────────────────────┐
│   AI ENGINE — FastAPI (Python)      │  Port 8000
│   LangGraph · Qwen 3:8B · ChromaDB  │
└─────────────────────────────────────┘
```

**Règle absolue de communication :**
- Le frontend ne parle JAMAIS directement à FastAPI.
- Tout transite par le NestJS Gateway.
- FastAPI est un service interne uniquement.

---

##  CONTRAINTES TECHNIQUES CRITIQUES

### Modèle LLM : Qwen 3:8B via Ollama UNIQUEMENT
```python
# Configuration unique — PAS de multi-modèles différents
LLM_CONFIG = {
    "provider": "ollama",
    "model": "qwen3:8b",
    "base_url": "http://localhost:11434",
    "temperature": 0.1,      # Faible pour outputs structurés
    "num_predict": 1024,
    "num_ctx": 4096,
}
```

### Stratégie VRAM "One-at-a-Time"
- **UN SEUL** modèle Qwen 3:8B est chargé en mémoire à la fois.
- Chaque "agent" est une **instance séparée** `ChatOllama` avec son propre `system_prompt` et sa propre **collection ChromaDB**.
- Ils ne tournent PAS en parallèle — séquentiellement : Analyste → Auditeur → Closer.
- Entre les agents, l'état LangGraph est sérialisé en dict Python pour libérer le contexte.
- Ajoute un `asyncio.sleep(0.1)` entre les appels pour stabiliser Ollama.

### Isolation RAG par Agent
Chaque agent a **sa propre collection ChromaDB** :
```
chroma_db/
├── hr_analyst_docs/       ← contexte extraction entités RH
├── hr_auditor_policies/   ← politiques congés & onboarding
├── hr_closer_templates/   ← templates JSON sortie RH
├── finance_analyst_docs/
├── finance_auditor_policies/
├── finance_closer_templates/
├── ops_analyst_docs/
├── ops_auditor_policies/
└── ops_closer_templates/
```

---

##  SMART ROUTER (Fonctionnalité #1 Différenciateur)

### Objectif
L'utilisateur tape sa demande en langage naturel. **Aucun dropdown.** Le système détecte automatiquement le département.

### Implémentation dans NestJS Gateway
```typescript
// smart-router.service.ts
// Niveau 1 : Détection par mots-clés ultra-rapide (< 1ms, pas de LLM)
const HR_SIGNALS = ["congé", "leave", "onboarding", "offboarding", "employé", "recrutement", "préavis", "vacances", "arrêt maladie"];
const FINANCE_SIGNALS = ["dépense", "expense", "remboursement", "facture", "budget", "achat", "fournisseur", "reimburs", "invoice"];
const OPS_SIGNALS = ["salle", "réservation", "véhicule", "équipement", "logistique", "bureau", "facility", "maintenance", "inventaire"];

// Niveau 2 : Si ambiguïté (score < 0.6), appel Qwen 3:8B avec prompt minimal
// Niveau 3 : Si toujours ambigu, retourner confidence_score avec 3 options pour l'UI
```

### Réponse du Router
```typescript
interface RouterResult {
  detected_department: "HR" | "Finance" | "Operations";
  confidence: number;        // 0.0 à 1.0
  method: "keywords" | "llm" | "ambiguous";
  alternatives?: Array;
}
```

### Comportement UI
- Confidence > 0.8 : Auto-route direct, badge vert "Détecté automatiquement"
- Confidence 0.5–0.8 : Pré-sélectionne mais affiche "Confirmez-vous : HR ?" avec boutons
- Confidence < 0.5 : Affiche 3 options avec scores pour que l'utilisateur choisisse

---

##  LES 3 PIPELINES DÉPARTEMENTAUX

Chaque département = 3 agents Qwen 3:8B en séquence avec RAG isolé.

### Structure commune des agents

```python
# Pattern commun — À répliquer pour chaque département
class BaseAgent:
    def __init__(self, collection_name: str, system_prompt: str):
        self.llm = ChatOllama(model="qwen3:8b", temperature=0.1)
        self.vectorstore = Chroma(
            collection_name=collection_name,
            embedding_function=OllamaEmbeddings(model="qwen3:8b"),
            persist_directory="./chroma_db"
        )
        self.retriever = self.vectorstore.as_retriever(search_kwargs={"k": 3})
        self.system_prompt = system_prompt
```

---

###  DÉPARTEMENT 1 : Human Resources

#### Agent 1 — Analyste RH
```
Collection RAG : hr_analyst_docs
Rôle : Extraire les entités clés de la demande RH
Documents RAG : Définitions des types d'événements, formats de dates acceptés,
                exemples de demandes bien formées vs mal formées

System Prompt :
"Tu es un Analyste RH expert. Extrais les entités suivantes de la demande :
nom de l'employé, type d'événement (Leave/Onboarding/Offboarding), dates,
durée. Réponds UNIQUEMENT en JSON. Ne fais aucun calcul de conformité."
```

#### Agent 2 — Auditeur RH
```
Collection RAG : hr_auditor_policies
Rôle : Vérifier la conformité aux politiques RH
Documents RAG (hardcodés) :
  - "La durée maximale de congé annuel est de 25 jours ouvrés par an."
  - "Le préavis minimum pour un congé est de 14 jours calendaires."
  - "La période de préavis pour offboarding est de 30 jours minimum."
  - "Les congés maladie ne nécessitent pas de préavis mais requièrent un certificat."
  - "L'onboarding doit être planifié au minimum 7 jours avant la date de début."
  - "Les congés en août sont soumis à validation managériale spéciale."

System Prompt :
"Tu es un Auditeur RH strict. Voici les politiques applicables : {rag_context}
Voici les données extraites : {analyst_output}
Détermine is_compliant (true/false) et le compliance_code parmi :
LEAVE_OK, LEAVE_EXCEEDED, NOTICE_INSUFFICIENT, ONBOARDING_OK, ONBOARDING_DELAY,
OFFBOARDING_OK, OFFBOARDING_NOTICE_MISSING. Justifie en une phrase."
```

#### Agent 3 — Closer RH
```
Collection RAG : hr_closer_templates
Rôle : Produire le JSON final structuré
System Prompt :
"Tu es un générateur JSON RH. Produis UNIQUEMENT le JSON suivant, sans markdown,
sans explication, sans texte avant ou après le JSON pur."

Schema de sortie :
{
  "department": "HR",
  "workflow_trigger": "employee_lifecycle",
  "employee_name": "string",
  "event_type": "Leave|Onboarding|Offboarding|Unknown",
  "timeline": {
    "start_date": "YYYY-MM-DD ou null",
    "end_date": "YYYY-MM-DD ou null",
    "duration_days": integer ou null,
    "notification_date": "YYYY-MM-DD ou null"
  },
  "rag_audit": {
    "is_compliant": boolean,
    "compliance_code": "string",
    "justification": "string",
    "confidence_score": float (0.0-1.0)
  }
}
```

---

###  DÉPARTEMENT 2 : Finance & Procurement

#### Agent 1 — Analyste Finance
```
Collection RAG : finance_analyst_docs
Documents RAG :
  - "Les catégories de dépenses acceptées : Client Entertainment, Travel, Equipment,
     Software, Office Supplies, Training."
  - "Toute dépense sans vendor identifiable est rejetée automatiquement."
  - "Les devises acceptées : USD, EUR, GBP, CAD. Convertir en USD si autre devise."
```

#### Agent 2 — Auditeur Finance
```
Collection RAG : finance_auditor_policies
Documents RAG (plafonds de dépenses) :
  - "Client Entertainment : plafond $500 par événement."
  - "Travel (vols) : plafond $1500 par trajet."
  - "Travel (hôtel) : plafond $200 par nuit."
  - "Equipment : plafond $2000 par item, nécessite approbation manager si > $500."
  - "Software : plafond $300/mois par outil, liste blanche requise."
  - "Office Supplies : plafond $150 par commande."
  - "Training : plafond $1000 par employé par an."
  - "Toute dépense > $1000 nécessite deux approbations."
```

#### Agent 3 — Closer Finance
```
Schema de sortie :
{
  "department": "Finance",
  "workflow_trigger": "expense_claim",
  "transaction": {
    "amount": float,
    "currency": "USD",
    "vendor": "string",
    "category": "Client Entertainment|Travel|Equipment|Software|Office Supplies|Training",
    "business_justification": "string"
  },
  "rag_audit": {
    "is_compliant": boolean,
    "found_limit_cap": float,
    "overage_amount": float ou null,
    "policy_source_snippet": "string (extrait exact de la politique)",
    "approval_required": boolean,
    "confidence_score": float
  }
}
```

---

###  DÉPARTEMENT 3 : Operations

#### Agent 1 — Analyste Ops
```
Collection RAG : ops_analyst_docs
Documents RAG :
  - "Les ressources réservables : salles A1-A10, B1-B5, véhicules V01-V10,
     équipements E001-E050."
  - "Format de réservation : ressource + date + heure début + durée + demandeur."
```

#### Agent 2 — Auditeur Ops
```
Collection RAG : ops_auditor_policies
Documents RAG :
  - "Les salles ne peuvent être réservées que 72h à l'avance maximum."
  - "Les véhicules nécessitent 48h de préavis minimum."
  - "Urgence Critical : réservation possible dans les 2h, nécessite approbation Direction."
  - "Urgence Expedited : réservation possible dans les 24h, nécessite approbation Manager."
  - "Aucune réservation de salle les weekends sauf approbation spéciale."
  - "Les équipements lourds (> 50kg) nécessitent 2 opérateurs certifiés."
  - "La capacité maximale des salles doit respecter les normes incendie."
```

#### Agent 3 — Closer Ops
```
Schema de sortie :
{
  "department": "Operations",
  "workflow_trigger": "facility_logistics",
  "operational_assets": ["string"],
  "urgency_tier": "Routine|Expedited|Critical",
  "rag_audit": {
    "is_compliant": boolean,
    "policy_justification": "string",
    "blocking_rules": ["string"] ou [],
    "confidence_score": float
  }
}
```

---

##  GUARDRAILS DÉFENSIFS — NIVEAU PRODUCTION

### 1. Safe JSON Extractor (Python)
```python
import re
import json
from typing import Optional, Dict, Any

def safe_extract_json(raw_text: Optional[str], fallback: Dict[str, Any]) -> Dict[str, Any]:
    """
    Extrait le JSON d'une réponse LLM de manière défensive.
    Gère : None, chaîne vide, markdown backticks, texte parasite avant/après.
    """
    if not raw_text or not isinstance(raw_text, str):
        return fallback

    text = raw_text.strip()
    if not text:
        return fallback

    # Stratégie 1 : Extraire depuis bloc ```json ... ```
    md_match = re.search(r'```(?:json)?\s*(\{.*?\})\s*```', text, re.DOTALL)
    if md_match:
        text = md_match.group(1)

    # Stratégie 2 : Extraire le premier {...} valide
    brace_match = re.search(r'\{.*\}', text, re.DOTALL)
    if brace_match:
        text = brace_match.group(0)

    # Stratégie 3 : Parser avec gestion d'erreur
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        # Stratégie 4 : Nettoyer les trailing commas et réessayer
        cleaned = re.sub(r',\s*([}\]])', r'\1', text)
        try:
            return json.loads(cleaned)
        except json.JSONDecodeError:
            return fallback
```

### 2. LangGraph State avec defaults stricts
```python
from typing import TypedDict, Optional, Any

class PipelineState(TypedDict, total=False):
    # Inputs (toujours fournis)
    raw_request: str
    department: str          # "HR" | "Finance" | "Operations" — JAMAIS None
    detected_by_router: bool

    # Outputs inter-agents (initialisés à None)
    analyst_output: Optional[Dict[str, Any]]
    auditor_output: Optional[Dict[str, Any]]
    final_output: Optional[Dict[str, Any]]

    # Metadata
    confidence_score: float
    pipeline_errors: list    # Log des erreurs non-fatales
    processing_time_ms: int

def get_default_state(department: str, raw_request: str) -> PipelineState:
    """Initialise l'état avec tous les defaults — AUCUN champ ne peut être None."""
    return {
        "raw_request": raw_request or "",
        "department": department,  # Hardcodé ici — jamais perdu
        "detected_by_router": False,
        "analyst_output": None,
        "auditor_output": None,
        "final_output": None,
        "confidence_score": 0.0,
        "pipeline_errors": [],
        "processing_time_ms": 0,
    }
```

### 3. Fallbacks JSON par département
```python
HR_FALLBACK = {
    "department": "HR", "workflow_trigger": "employee_lifecycle",
    "employee_name": "Unknown", "event_type": "Unknown",
    "timeline": {"start_date": None, "end_date": None, "duration_days": None, "notification_date": None},
    "rag_audit": {"is_compliant": False, "compliance_code": "PIPELINE_ERROR",
                  "justification": "Pipeline error — manual review required", "confidence_score": 0.0}
}
FINANCE_FALLBACK = {
    "department": "Finance", "workflow_trigger": "expense_claim",
    "transaction": {"amount": 0.0, "currency": "USD", "vendor": "Unknown",
                    "category": "Unknown", "business_justification": "Pipeline error"},
    "rag_audit": {"is_compliant": False, "found_limit_cap": 0.0, "overage_amount": None,
                  "policy_source_snippet": "Pipeline error", "approval_required": True, "confidence_score": 0.0}
}
OPS_FALLBACK = {
    "department": "Operations", "workflow_trigger": "facility_logistics",
    "operational_assets": [], "urgency_tier": "Routine",
    "rag_audit": {"is_compliant": False, "policy_justification": "Pipeline error",
                  "blocking_rules": ["PIPELINE_ERROR"], "confidence_score": 0.0}
}
```

---

##  STRUCTURE DU PROJET

```
hackathon-rag-engine/
│
├──  ai-engine/                    # FastAPI — Port 8000
│   ├── main.py                      # FastAPI app + endpoints
│   ├── database.py                  # Init ChromaDB (9 collections)
│   ├── schemas.py                   # Pydantic schemas + LangGraph State
│   ├── agents.py                    # Agents Qwen 3:8B (Analyste/Auditeur/Closer)
│   ├── graphs.py                    # LangGraph pipelines × 3 depts
│   ├── router.py                    # Smart Router Python-side (si besoin)
│   ├── requirements.txt
│   └── .env.example
│
├──  gateway/                      # NestJS + Bun — Port 4000
│   ├── src/
│   │   ├── app.module.ts
│   │   ├── smart-router/
│   │   │   ├── smart-router.service.ts   # Logique de détection dept.
│   │   │   └── smart-router.module.ts
│   │   ├── compliance/
│   │   │   ├── compliance.controller.ts  # POST /api/compliance
│   │   │   ├── compliance.service.ts     # Proxy vers FastAPI
│   │   │   └── compliance.module.ts
│   │   └── health/
│   │       └── health.controller.ts      # GET /health
│   ├── package.json                      # Bun comme runtime
│   └── .env.example
│
├── frontend/                     # Next.js 14 — Port 3000
│   ├── src/
│   │   ├── app/
│   │   │   ├── page.tsx             # Page principale
│   │   │   ├── layout.tsx
│   │   │   └── globals.css
│   │   ├── components/
│   │   │   ├── RequestForm.tsx      # Textarea + Smart Router UI
│   │   │   ├── DepartmentBadge.tsx  # Badge détection auto
│   │   │   ├── ResultPanel.tsx      # JSON avec syntax highlighting
│   │   │   ├── ConfidenceBar.tsx    # Barre de confiance animée
│   │   │   └── PipelineTrace.tsx    # Visualisation Analyste→Auditeur→Closer
│   │   └── lib/
│   │       └── api.ts               # Client vers NestJS Gateway
│   ├── package.json
│   └── tailwind.config.ts
│
├── docker-compose.yml               # Lance tout en une commande
└── README.md                        # Guide de démo hackathon
```

---

##  FRONTEND NEXT.JS — SPECS DÉTAILLÉES

### Page principale (/)
Layout dark mode élégant avec :

**1. Zone de saisie intelligente**
- Grande textarea avec placeholder : *"Décrivez votre demande en langage naturel..."*
- En bas de la textarea, pendant la frappe (debounce 500ms) :
  - Badge animé qui s'affiche : `🔍 Analyse en cours...` puis `✅ HR détecté (94%)`
  - Barre de confiance colorée (rouge → orange → vert selon le score)
  - Petit texte : *"Détecté automatiquement · Changer manuellement ↓"*
- Bouton discret pour override manuel du département

**2. Bouton Submit**
- État loading : spinner + *"Pipeline en cours..."*
- Désactivé pendant le traitement

**3. Panel de résultats (slide-in depuis la droite)**
- Header avec le département et badge confiance
- **Trace du pipeline** : 3 étapes avec checkmarks animés
  ```
   Analyste    →    Auditeur    →   Closer
  "Extraction"      "Vérification"     "Structuration"
  ```
- **JSON coloré** avec syntax highlighting (bibliothèque `react-json-view` ou équivalent)
- Badge COMPLIANT (vert) ou NON-COMPLIANT (rouge) bien visible
- Temps de traitement en ms

### Animations (Framer Motion)
- Entrée du panel résultat : slide depuis la droite
- Les checkmarks du pipeline s'animent séquentiellement
- Le badge de confiance fait un "pulse" à l'apparition
- Transitions fluides entre les états loading/result/error

---

##  API CONTRACTS

### NestJS Gateway → Frontend

**POST /api/compliance**
```typescript
// Request
{
  "request_text": "string",
  "department_override": "HR" | "Finance" | "Operations" | null
}

// Response
{
  "router_result": {
    "detected_department": "HR",
    "confidence": 0.94,
    "method": "keywords"
  },
  "pipeline_result": { /* JSON structuré du département */ },
  "processing_time_ms": 2340,
  "pipeline_trace": [
    { "agent": "Analyste", "status": "success", "duration_ms": 780 },
    { "agent": "Auditeur", "status": "success", "duration_ms": 950 },
    { "agent": "Closer",   "status": "success", "duration_ms": 610 }
  ]
}
```

**POST /api/router/detect** (appel séparé pour le debounce UI)
```typescript
// Request
{ "text": "string" }
// Response
{ "department": "HR", "confidence": 0.94, "method": "keywords" }
```

### NestJS Gateway → FastAPI (interne)

**POST /internal/process**
```python
# Request
{
    "request_text": "string",
    "department": "HR" | "Finance" | "Operations"
}
# Response : JSON structuré du département
```

---

##  INSTRUCTIONS DE DÉMARRAGE (docker-compose)

```yaml
# docker-compose.yml
version: "3.9"
services:
  ollama:
    image: ollama/ollama
    ports: ["11434:11434"]
    volumes: ["ollama_data:/root/.ollama"]

  ai-engine:
    build: ./ai-engine
    ports: ["8000:8000"]
    environment:
      - OLLAMA_BASE_URL=http://ollama:11434
    depends_on: [ollama]

  gateway:
    build: ./gateway
    ports: ["4000:4000"]
    environment:
      - AI_ENGINE_URL=http://ai-engine:8000
    depends_on: [ai-engine]

  frontend:
    build: ./frontend
    ports: ["3000:3000"]
    environment:
      - NEXT_PUBLIC_GATEWAY_URL=http://localhost:4000
    depends_on: [gateway]

volumes:
  ollama_data:
```

**Commandes :**
```bash
# Tout lancer
docker-compose up --build

# Pull Qwen 3:8B dans Ollama
docker exec -it  ollama pull qwen3:8b

# Accéder à l'app
open http://localhost:3000
```

---

##  CHECKLIST DE QUALITÉ — À RESPECTER ABSOLUMENT

### Python / FastAPI
- [ ] Toutes les variables LLM passent par `safe_extract_json()` avant utilisation
- [ ] Chaque agent a `try/except` avec fallback vers le dict de secours du département
- [ ] `get_default_state()` est appelé en début de chaque pipeline — jamais de None
- [ ] Les 9 collections ChromaDB sont créées au démarrage si elles n'existent pas
- [ ] `asyncio.sleep(0.1)` entre les appels agents pour stabiliser Ollama
- [ ] Logging structuré (JSON logs) pour chaque appel agent avec durée

### NestJS / Bun
- [ ] Le Smart Router est un service injectable avec son propre module
- [ ] Timeout de 30s sur les appels vers FastAPI (Qwen peut être lent)
- [ ] Retry automatique × 2 si FastAPI timeout
- [ ] CORS configuré pour Next.js (port 3000)
- [ ] Validation des inputs avec class-validator

### Next.js / React
- [ ] Debounce 500ms sur le Smart Router pendant la frappe
- [ ] Gestion des états : idle / detecting / processing / success / error
- [ ] Affichage de l'erreur si le pipeline échoue (pas de crash silencieux)
- [ ] Le JSON result est scrollable si trop long
- [ ] Responsive (mobile acceptable pour la démo)

---

##  SCÉNARIOS DE DÉMO PRÊTS (À inclure dans README)

```markdown
### Démo 1 — RH Conforme 
"Bonjour, je suis Ahmed Benali et je souhaite poser une demande de congé
du 15 juillet au 2 août 2025. J'ai informé mon manager il y a 3 semaines."
Résultat attendu : HR · Leave · LEAVE_OK · is_compliant: true

### Démo 2 — RH Non-conforme 
"Je dois partir demain matin pour 3 semaines de vacances.
Mon nom est Sofia Ramirez."
Résultat attendu : HR · Leave · NOTICE_INSUFFICIENT · is_compliant: false

### Démo 3 — Finance Non-conforme 
"J'ai dépensé 850$ pour un dîner client chez Le Grand Véfour avec
notre client Airbus. Besoin de remboursement."
Résultat attendu : Finance · Client Entertainment · cap $500 · is_compliant: false

### Démo 4 — Finance Conforme 
"Remboursement billet d'avion Paris-Londres 320€ pour réunion
commerciale chez GSK le 10 juin."
Résultat attendu : Finance · Travel · under cap · is_compliant: true

### Démo 5 — Ops Urgent 
"URGENT : La salle de présentation B3 est nécessaire dans 1 heure
pour accueillir le PDG d'un partenaire stratégique."
Résultat attendu : Operations · Critical · approval_required: true

### Démo 6 — Smart Router Ambigu 
"J'ai besoin d'aide pour mon départ."
Résultat attendu : Ambiguité détectée · UI propose HR (offboarding) vs Ops (véhicule)
```

---

##  ORDRE DE GÉNÉRATION DU CODE

Génère les fichiers dans cet ordre précis :

1. `ai-engine/schemas.py` — Pydantic schemas + LangGraph State
2. `ai-engine/database.py` — Init 9 collections ChromaDB
3. `ai-engine/agents.py` — 9 agents Qwen (3 × 3 depts)
4. `ai-engine/graphs.py` — 3 LangGraph pipelines
5. `ai-engine/main.py` — FastAPI + endpoints
6. `gateway/src/smart-router/smart-router.service.ts`
7. `gateway/src/compliance/compliance.controller.ts`
8. `gateway/src/compliance/compliance.service.ts`
9. `gateway/src/app.module.ts`
10. `frontend/src/components/RequestForm.tsx`
11. `frontend/src/components/ResultPanel.tsx`
12. `frontend/src/components/PipelineTrace.tsx`
13. `frontend/src/app/page.tsx`
14. `frontend/src/lib/api.ts`
15. `docker-compose.yml`
16. `README.md` avec scénarios de démo

**Pour chaque fichier :**
- Commence par un commentaire bloc expliquant le rôle du fichier
- Implémentation complète — aucun `# TODO` ou `pass`
- Imports explicites en haut
- Gestion d'erreur à chaque point de défaillance possible
