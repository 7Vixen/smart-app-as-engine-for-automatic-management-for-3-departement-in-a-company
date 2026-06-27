"""
database.py — ChromaDB Initialization & RAG Document Seeding
=============================================================
Rôle : Initialise les 9 collections ChromaDB isolées par agent/département.
Seed les documents RAG hardcodés (politiques, templates, définitions) au démarrage.
Utilise les embeddings par défaut de ChromaDB (all-MiniLM-L6-v2) pour le seeding,
ce qui évite la dépendance à Ollama au démarrage.
"""

import os
import logging
from typing import Dict, List
from chromadb import PersistentClient
from chromadb.config import Settings

logger = logging.getLogger("ai-engine.database")

# =============================================================================
# CONFIGURATION
# =============================================================================

CHROMA_PERSIST_DIR = os.getenv("CHROMA_PERSIST_DIR", "./chroma_db")

# Les 9 collections organisées par département et rôle d'agent
COLLECTIONS = {
    # HR Department
    "hr_analyst_docs": [
        "Les types d'événements RH acceptés sont : Leave (congé annuel, maladie, sans solde), Onboarding (intégration nouveau collaborateur), Offboarding (départ collaborateur).",
        "Les formats de dates acceptés sont : DD/MM/YYYY, YYYY-MM-DD, et formulations relatives comme 'dans 2 semaines', 'le mois prochain'.",
        "Une demande bien formée contient : le nom de l'employé, le type d'événement, les dates (début et fin si applicable), et le contexte de notification.",
        "Une demande mal formée manque d'informations critiques : pas de nom, pas de dates, type d'événement ambigu.",
        "Les entités à extraire sont : employee_name (string), event_type (Leave|Onboarding|Offboarding), start_date, end_date, duration_days, notification_date.",
        "Si le type d'événement n'est pas clair, classer comme 'Unknown' et ne pas deviner.",
    ],
    "hr_auditor_policies": [
        "La durée maximale de congé annuel est de 25 jours ouvrés par an.",
        "Le préavis minimum pour un congé est de 14 jours calendaires.",
        "La période de préavis pour offboarding est de 30 jours minimum.",
        "Les congés maladie ne nécessitent pas de préavis mais requièrent un certificat médical.",
        "L'onboarding doit être planifié au minimum 7 jours avant la date de début.",
        "Les congés en août sont soumis à validation managériale spéciale.",
        "Le congé sans solde est limité à 10 jours par an et nécessite l'approbation du directeur.",
        "Tout congé dépassant 5 jours consécutifs nécessite un backup désigné.",
    ],
    "hr_closer_templates": [
        'Le format de sortie JSON RH doit contenir : department, workflow_trigger, employee_name, event_type, timeline (start_date, end_date, duration_days, notification_date), rag_audit (is_compliant, compliance_code, justification, confidence_score).',
        'Les compliance_codes valides pour RH sont : LEAVE_OK, LEAVE_EXCEEDED, NOTICE_INSUFFICIENT, ONBOARDING_OK, ONBOARDING_DELAY, OFFBOARDING_OK, OFFBOARDING_NOTICE_MISSING.',
        'Le workflow_trigger pour RH est toujours "employee_lifecycle".',
        'Le confidence_score doit refléter la qualité des données extraites : 1.0 = toutes les données claires, 0.5 = certaines données inférées, 0.0 = données manquantes.',
    ],

    # Finance Department
    "finance_analyst_docs": [
        "Les catégories de dépenses acceptées : Client Entertainment, Travel, Equipment, Software, Office Supplies, Training.",
        "Toute dépense sans vendor (fournisseur) identifiable est rejetée automatiquement.",
        "Les devises acceptées : USD, EUR, GBP, CAD. Convertir en USD si autre devise.",
        "Les taux de conversion approximatifs : 1 EUR = 1.10 USD, 1 GBP = 1.27 USD, 1 CAD = 0.74 USD.",
        "Les entités à extraire : amount (float), currency (string), vendor (string), category (string), business_justification (string).",
        "Si le montant n'est pas spécifié clairement, extraire 0.0 et marquer comme données incomplètes.",
    ],
    "finance_auditor_policies": [
        "Client Entertainment : plafond $500 par événement.",
        "Travel (vols) : plafond $1500 par trajet.",
        "Travel (hôtel) : plafond $200 par nuit.",
        "Equipment : plafond $2000 par item, nécessite approbation manager si > $500.",
        "Software : plafond $300/mois par outil, liste blanche requise.",
        "Office Supplies : plafond $150 par commande.",
        "Training : plafond $1000 par employé par an.",
        "Toute dépense > $1000 nécessite deux approbations.",
        "Les reçus originaux sont obligatoires pour toute dépense > $50.",
        "Les dépenses récurrentes (abonnements) doivent être pré-approuvées trimestriellement.",
    ],
    "finance_closer_templates": [
        'Le format de sortie JSON Finance doit contenir : department, workflow_trigger, transaction (amount, currency, vendor, category, business_justification), rag_audit (is_compliant, found_limit_cap, overage_amount, policy_source_snippet, approval_required, confidence_score).',
        'Le workflow_trigger pour Finance est toujours "expense_claim".',
        'overage_amount est calculé comme : amount - found_limit_cap si amount > found_limit_cap, sinon null.',
        'approval_required est true si : amount > $1000, ou si la catégorie est Equipment et amount > $500.',
    ],

    # Operations Department
    "ops_analyst_docs": [
        "Les ressources réservables : salles A1-A10, B1-B5, véhicules V01-V10, équipements E001-E050.",
        "Format de réservation : ressource + date + heure début + durée + demandeur.",
        "Les salles A sont des salles de réunion standard (capacité 10-20 personnes).",
        "Les salles B sont des salles de conférence (capacité 30-100 personnes).",
        "Les véhicules V01-V05 sont des véhicules légers, V06-V10 sont des utilitaires.",
        "Les entités à extraire : operational_assets (liste), reservation_date, start_time, duration, requester_name, urgency_tier.",
    ],
    "ops_auditor_policies": [
        "Les salles ne peuvent être réservées que 72h à l'avance maximum.",
        "Les véhicules nécessitent 48h de préavis minimum.",
        "Urgence Critical : réservation possible dans les 2h, nécessite approbation Direction.",
        "Urgence Expedited : réservation possible dans les 24h, nécessite approbation Manager.",
        "Aucune réservation de salle les weekends sauf approbation spéciale.",
        "Les équipements lourds (> 50kg) nécessitent 2 opérateurs certifiés.",
        "La capacité maximale des salles doit respecter les normes incendie.",
        "Les véhicules utilitaires (V06-V10) nécessitent un permis catégorie B minimum.",
        "Toute réservation de salle B nécessite une justification métier.",
    ],
    "ops_closer_templates": [
        'Le format de sortie JSON Operations doit contenir : department, workflow_trigger, operational_assets (liste), urgency_tier (Routine|Expedited|Critical), rag_audit (is_compliant, policy_justification, blocking_rules, confidence_score).',
        'Le workflow_trigger pour Operations est toujours "facility_logistics".',
        'blocking_rules est une liste des règles qui bloquent la réservation, vide si tout est conforme.',
        'urgency_tier est déterminé par le délai de la demande : > 72h = Routine, 24-72h = Expedited, < 24h = Critical.',
    ],
}


# =============================================================================
# INITIALIZATION
# =============================================================================

def get_chroma_client() -> PersistentClient:
    """Crée et retourne le client ChromaDB persistant."""
    logger.info(f"Initializing ChromaDB at: {CHROMA_PERSIST_DIR}")
    return PersistentClient(
        path=CHROMA_PERSIST_DIR
    )


def init_collections(client: PersistentClient) -> Dict[str, any]:
    """
    Crée les 9 collections ChromaDB si elles n'existent pas.
    Seed les documents RAG hardcodés dans chaque collection.
    Utilise les embeddings par défaut de ChromaDB (all-MiniLM-L6-v2).
    Retourne un dict {collection_name: collection}.
    """
    collections = {}

    for collection_name, documents in COLLECTIONS.items():
        logger.info(f"Initializing collection: {collection_name}")

        # Obtenir ou créer la collection
        # On utilise les embeddings par défaut de ChromaDB
        collection = client.get_or_create_collection(
            name=collection_name,
            metadata={"hnsw:space": "cosine"},
        )

        # Vérifier si la collection est déjà peuplée
        existing_count = collection.count()
        if existing_count > 0:
            logger.info(f"  Collection '{collection_name}' already has {existing_count} documents, skipping seed.")
            collections[collection_name] = collection
            continue

        # Seed les documents avec des IDs stables
        ids = [f"{collection_name}_doc_{i}" for i in range(len(documents))]
        metadatas = [{"source": "hardcoded_policy", "index": i} for i in range(len(documents))]

        collection.add(
            documents=documents,
            ids=ids,
            metadatas=metadatas,
        )
        logger.info(f"  Seeded {len(documents)} documents into '{collection_name}'")

        collections[collection_name] = collection

    logger.info(f"All {len(collections)} collections initialized successfully.")
    return collections


def get_collection_documents(collection_name: str) -> List[str]:
    """Retourne la liste des documents hardcodés pour une collection donnée."""
    return COLLECTIONS.get(collection_name, [])
