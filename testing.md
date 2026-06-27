# Multi-Departmental RAG Compliance & Routing Engine

Un projet de Hackathon complet démontrant l'utilisation de LangGraph, Qwen 3:8B (via Ollama) et ChromaDB avec une architecture microservices à 3 niveaux.

##  Architecture

1. **Frontend (Next.js 14)**: Interface utilisateur réactive avec Framer Motion. Port 3000.
2. **API Gateway (NestJS + Bun)**: Smart Router pour classifier les requêtes. Port 4000.
3. **AI Engine (FastAPI + Python)**: Pipelines LangGraph et agents Qwen 3:8B avec RAG ChromaDB. Port 8000.

##  Démarrage Rapide

1. Démarrez tous les services avec Docker Compose :
```bash
docker-compose up --build -d
```

2. Téléchargez le modèle Qwen 3:8B dans le conteneur Ollama (Requis) :
```bash
docker ps # Trouvez l'ID ou le nom du conteneur Ollama (ex: hackathon-rag-engine-ollama-1)
docker exec -it <nom_du_conteneur_ollama> ollama pull qwen3:8b
```

3. Accédez à l'application web :
Ouvrez [http://localhost:3000](http://localhost:3000) dans votre navigateur.

## Scénarios de Démo

Voici quelques requêtes que vous pouvez utiliser pour tester le système :

### Démo 1 — RH Conforme ✅
> "Bonjour, je suis Ahmed Benali et je souhaite poser une demande de congé du 15 juillet au 2 août 2025. J'ai informé mon manager il y a 3 semaines."
- **Résultat attendu :** HR · Leave · LEAVE_OK · is_compliant: true

### Démo 2 — RH Non-conforme ❌
> "Je dois partir demain matin pour 3 semaines de vacances. Mon nom est Sofia Ramirez."
- **Résultat attendu :** HR · Leave · NOTICE_INSUFFICIENT · is_compliant: false

### Démo 3 — Finance Non-conforme ❌
> "J'ai dépensé 850$ pour un dîner client chez Le Grand Véfour avec notre client Airbus. Besoin de remboursement."
- **Résultat attendu :** Finance · Client Entertainment · cap $500 · is_compliant: false

### Démo 4 — Finance Conforme ✅
> "Remboursement billet d'avion Paris-Londres 320€ pour réunion commerciale chez GSK le 10 juin."
- **Résultat attendu :** Finance · Travel · under cap · is_compliant: true

### Démo 5 — Ops Urgent 🚨
> "URGENT : La salle de présentation B3 est nécessaire dans 1 heure pour accueillir le PDG d'un partenaire stratégique."
- **Résultat attendu :** Operations · Critical · approval_required: true

### Démo 6 — Smart Router Ambigu 🤔
> "J'ai besoin d'aide pour mon départ."
- **Résultat attendu :** Ambiguité détectée · UI propose HR (offboarding) vs Ops (véhicule)
