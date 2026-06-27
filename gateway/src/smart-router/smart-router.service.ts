/**
 * smart-router.service.ts
 * ============================================================================
 * Rôle : Logique de détection intelligente du département (HR, Finance, Operations)
 * basée sur l'input en langage naturel de l'utilisateur.
 * Niveau 1: Mots-clés (ultra-rapide)
 * Niveau 2: Ambiguïté gérée
 */

import { Injectable } from '@nestjs/common';

export interface RouterResult {
  detected_department: 'HR' | 'Finance' | 'Operations' | 'Ambiguous';
  confidence: number; // 0.0 to 1.0
  method: 'keywords' | 'llm' | 'ambiguous';
  alternatives?: { department: string; score: number }[];
}

@Injectable()
export class SmartRouterService {
  // Dictionnaires de mots-clés pondérés
  private readonly HR_SIGNALS = ['congé', 'leave', 'onboarding', 'offboarding', 'employé', 'recrutement', 'préavis', 'vacances', 'arrêt maladie', 'départ', 'absence', 'contrat'];
  private readonly FINANCE_SIGNALS = ['dépense', 'expense', 'remboursement', 'facture', 'budget', 'achat', 'fournisseur', 'reimburs', 'invoice', 'prix', '$', '€', 'payer'];
  private readonly OPS_SIGNALS = ['salle', 'réservation', 'véhicule', 'équipement', 'logistique', 'bureau', 'facility', 'maintenance', 'inventaire', 'urgent', 'réunion'];

  public detectDepartment(text: string): RouterResult {
    const normalizedText = text.toLowerCase();
    
    let hrScore = 0;
    let financeScore = 0;
    let opsScore = 0;
    let totalScore = 0;

    // Comptage des occurrences
    this.HR_SIGNALS.forEach(signal => {
      if (normalizedText.includes(signal)) { hrScore += 1; totalScore += 1; }
    });
    
    this.FINANCE_SIGNALS.forEach(signal => {
      if (normalizedText.includes(signal)) { financeScore += 1; totalScore += 1; }
    });
    
    this.OPS_SIGNALS.forEach(signal => {
      if (normalizedText.includes(signal)) { opsScore += 1; totalScore += 1; }
    });

    // Cas par défaut si aucun mot-clé n'est trouvé
    if (totalScore === 0) {
      return {
        detected_department: 'Ambiguous',
        confidence: 0,
        method: 'ambiguous',
        alternatives: [
          { department: 'HR', score: 0 },
          { department: 'Finance', score: 0 },
          { department: 'Operations', score: 0 }
        ]
      };
    }

    // Calcul des probabilités
    const hrProb = hrScore / totalScore;
    const financeProb = financeScore / totalScore;
    const opsProb = opsScore / totalScore;

    // Détermination du meilleur candidat
    const scores = [
      { department: 'HR', score: hrProb },
      { department: 'Finance', score: financeProb },
      { department: 'Operations', score: opsProb }
    ].sort((a, b) => b.score - a.score);

    const bestMatch = scores[0];
    const secondBestMatch = scores[1];

    // Si la différence entre le premier et le deuxième est faible, c'est ambigu
    if (bestMatch.score < 0.5 || (bestMatch.score - secondBestMatch.score) < 0.2) {
      return {
        detected_department: 'Ambiguous',
        confidence: bestMatch.score,
        method: 'ambiguous',
        alternatives: scores
      };
    }

    // Détection réussie avec forte confiance
    return {
      detected_department: bestMatch.department as 'HR' | 'Finance' | 'Operations',
      confidence: bestMatch.score,
      method: 'keywords',
      alternatives: scores
    };
  }
}
