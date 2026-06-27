export interface RouterResult {
  detected_department: 'HR' | 'Finance' | 'Operations' | 'Ambiguous';
  confidence: number;
  method: 'keywords' | 'llm' | 'ambiguous' | 'override';
  alternatives?: { department: string; score: number }[];
}

export interface PipelineTrace {
  agent: string;
  status: 'success' | 'error' | 'skipped';
  duration_ms: number;
  error_message?: string;
}

export interface ComplianceResponse {
  router_result: RouterResult;
  pipeline_result: any;
  processing_time_ms: number;
  pipeline_trace: PipelineTrace[];
  pipeline_errors?: string[];
}

const GATEWAY_URL = process.env.NEXT_PUBLIC_GATEWAY_URL || 'http://localhost:4000';

export async function detectDepartment(text: string): Promise<RouterResult> {
  const res = await fetch(`${GATEWAY_URL}/api/router/detect`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ text }),
  });
  
  if (!res.ok) {
    throw new Error('Failed to detect department');
  }
  return res.json();
}

export async function submitCompliance(text: string, departmentOverride?: string | null): Promise<ComplianceResponse> {
  const res = await fetch(`${GATEWAY_URL}/api/compliance`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ 
      request_text: text,
      department_override: departmentOverride 
    }),
  });
  
  if (!res.ok) {
    throw new Error('Failed to process compliance request');
  }
  return res.json();
}
