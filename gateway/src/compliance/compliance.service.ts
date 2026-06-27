import { Injectable, Logger } from '@nestjs/common';
import axios from 'axios';
import { SmartRouterService } from '../smart-router/smart-router.service';

@Injectable()
export class ComplianceService {
  private readonly logger = new Logger(ComplianceService.name);
  private readonly AI_ENGINE_URL = process.env.AI_ENGINE_URL || 'http://localhost:8000';

  constructor(private readonly smartRouterService: SmartRouterService) {}

  async processRequest(requestText: string, departmentOverride: string | null) {
    let department = departmentOverride;
    let routerResult = null;

    if (!department) {
      routerResult = this.smartRouterService.detectDepartment(requestText);
      department = routerResult.detected_department;
      
      if (department === 'Ambiguous') {
         // Dans un vrai scénario, on retournerait ici pour demander à l'utilisateur de choisir
         // Pour le hackathon, on force le meilleur score si ambigu, ou HR par défaut
         department = routerResult.alternatives?.[0]?.department || 'HR';
      }
    } else {
        routerResult = {
            detected_department: department,
            confidence: 1.0,
            method: 'override'
        };
    }

    this.logger.log(`Routing request to department: ${department}`);

    try {
      const controller = new AbortController();
      const timeoutId = setTimeout(() => controller.abort(), 600000); // 10 minutes timeout

      const response = await fetch(`${this.AI_ENGINE_URL}/internal/process`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          request_text: requestText,
          department: department,
        }),
        signal: controller.signal,
      });

      clearTimeout(timeoutId);

      if (!response.ok) {
        throw new Error(`HTTP error! status: ${response.status}`);
      }

      const data = await response.json();

      return {
        router_result: routerResult,
        pipeline_result: data.pipeline_result,
        processing_time_ms: data.processing_time_ms,
        pipeline_trace: data.pipeline_trace,
        pipeline_errors: data.pipeline_errors || [],
      };
    } catch (error: any) {
      this.logger.error(`AI Engine processing failed: ${error.message}`);
      
      // Au lieu de jeter une 500, on renvoie un résultat avec l'erreur
      // Le frontend pourra afficher les détails
      return {
        router_result: routerResult,
        pipeline_result: {
          department: department,
          error: true,
          message: `Pipeline execution failed: ${error.message}`,
        },
        processing_time_ms: 0,
        pipeline_trace: [],
        pipeline_errors: [`Gateway error: ${error.message}`],
      };
    }
  }

  detectRouterOnly(text: string) {
    return this.smartRouterService.detectDepartment(text);
  }
}
