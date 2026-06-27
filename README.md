# Hackathon RAG Engine - Multi-Departmental RAG Compliance & Routing Engine

A comprehensive Hackathon project demonstrating the use of LangGraph, Qwen 3:8B (via Ollama), and ChromaDB within a robust 3-tier microservices architecture. This system automatically classifies user requests, verifies compliance against internal policies using Retrieval-Augmented Generation (RAG), and routes them to the appropriate departmental workflow (Human Resources, Finance, or Operations).

## Architecture Overview

The system is composed of three main microservices:

1. **Frontend (Next.js 14)** 
   A responsive user interface built with modern web standards and animated with Framer Motion. Runs on Port 3000.

2. **API Gateway (NestJS + Bun)** 
   Acts as a Smart Router to intelligently classify incoming requests and distribute them to the appropriate backend AI pipelines. Runs on Port 4000.

3. **AI Engine (FastAPI + Python)** 
   The core intelligence engine running LangGraph pipelines and Qwen 3:8B agents. It utilizes ChromaDB for fast and reliable RAG processes to check request compliance. Runs on Port 8000.

## Quick Start Guide

The entire stack is containerized for easy deployment. Follow these steps to get the project running locally.

### Prerequisites
- Docker and Docker Compose installed on your system.
- Ensure ports 3000, 4000, 8000, and 11434 are available.

### 1. Build and Start the Services

Open your terminal in the project root and run:

```bash
docker-compose up --build -d
```

### 2. Download the AI Model

The Ollama container requires the Qwen 3:8B model to function properly. Once the containers are running, execute the following command to download the model into the Ollama container:

```bash
docker exec -it <ollama_container_name> ollama pull qwen3:8b
```
*Note: Replace `<ollama_container_name>` with the actual name of your Ollama container (usually `hackathon-rag-engine-ollama-1`). You can find it by running `docker ps`.*

### 3. Access the Application

Once the model is downloaded, you can access the frontend application by opening your web browser and navigating to:

[http://localhost:3000](http://localhost:3000)

## Demo Scenarios

Below are a few example queries you can use to test the routing and compliance capabilities of the system.

### Scenario 1: Compliant HR Request
**Input:** "Bonjour, je suis Ahmed Benali et je souhaite poser une demande de congé du 15 juillet au 2 août 2025. J'ai informé mon manager il y a 3 semaines."

**Expected Result:** HR Pipeline | Category: Leave | Status: LEAVE_OK | is_compliant: true

### Scenario 2: Non-compliant HR Request
**Input:** "Je dois partir demain matin pour 3 semaines de vacances. Mon nom est Sofia Ramirez."

**Expected Result:** HR Pipeline | Category: Leave | Status: NOTICE_INSUFFICIENT | is_compliant: false

### Scenario 3: Non-compliant Finance Request
**Input:** "J'ai dépensé 850$ pour un dîner client chez Le Grand Véfour avec notre client Airbus. Besoin de remboursement."

**Expected Result:** Finance Pipeline | Category: Client Entertainment | Reason: Exceeds $500 cap | is_compliant: false

### Scenario 4: Compliant Finance Request
**Input:** "Remboursement billet d'avion Paris-Londres 320 euros pour réunion commerciale chez GSK le 10 juin."

**Expected Result:** Finance Pipeline | Category: Travel | Reason: Under cap | is_compliant: true

### Scenario 5: Urgent Operations Request
**Input:** "URGENT : La salle de présentation B3 est nécessaire dans 1 heure pour accueillir le PDG d'un partenaire stratégique."

**Expected Result:** Operations Pipeline | Category: Critical | approval_required: true

### Scenario 6: Ambiguous Smart Router Detection
**Input:** "J'ai besoin d'aide pour mon départ."

**Expected Result:** Ambiguity detected | The UI will propose clarification options between HR (offboarding) and Operations (vehicle/equipment return).

## Note

This project was created as part of a Hackathon. Feel free to explore and modify the code.
