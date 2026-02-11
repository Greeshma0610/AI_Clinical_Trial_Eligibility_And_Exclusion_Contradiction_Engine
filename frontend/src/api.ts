const API_BASE = import.meta.env.VITE_API_URL || '';

export interface PatientProfile {
  id: number;
  name?: string;
  age?: number;
  sex?: string;
  diagnosis?: string;
  clinical_data?: Record<string, unknown>;
  raw_profile_text?: string;
}

export interface TrialProtocol {
  id: number;
  title?: string;
  protocol_id?: string;
  inclusion_criteria: string[];
  exclusion_criteria: string[];
  extracted_entities: Record<string, unknown>;
}

export interface EligibilityResult {
  passed: boolean | null;
  message: string;
  criterion?: string;
  silent_exclusion?: boolean;
}

export interface EligibilityAnalysis {
  is_eligible: boolean;
  inclusion_results: EligibilityResult[];
  exclusion_results: EligibilityResult[];
  silent_exclusions: EligibilityResult[];
  ai_explanation: string;
}

export async function createPatientProfile(data: Partial<PatientProfile>): Promise<PatientProfile> {
  const res = await fetch(`${API_BASE}/api/patient-profiles`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(data),
  });
  if (!res.ok) throw new Error(await res.text());
  return res.json();
}

export async function uploadTrialProtocol(file: File, title?: string, protocolId?: string): Promise<TrialProtocol> {
  const form = new FormData();
  form.append('file', file);
  if (title) form.append('title', title);
  if (protocolId) form.append('protocol_id', protocolId);
  const res = await fetch(`${API_BASE}/api/trial-protocols/upload`, {
    method: 'POST',
    body: form,
  });
  if (!res.ok) throw new Error(await res.text());
  return res.json();
}

export async function analyzeEligibility(patientProfileId: number, trialProtocolId: number): Promise<EligibilityAnalysis> {
  const res = await fetch(`${API_BASE}/api/analyze`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      patient_profile_id: patientProfileId,
      trial_protocol_id: trialProtocolId,
    }),
  });
  if (!res.ok) throw new Error(await res.text());
  return res.json();
}

export async function listPatientProfiles(): Promise<PatientProfile[]> {
  const res = await fetch(`${API_BASE}/api/patient-profiles`);
  if (!res.ok) throw new Error(await res.text());
  return res.json();
}

export async function createSampleTrial(): Promise<TrialProtocol> {
  const res = await fetch(`${API_BASE}/api/trial-protocols/sample`, { method: 'POST' });
  if (!res.ok) throw new Error(await res.text());
  return res.json();
}

export async function listTrialProtocols(): Promise<TrialProtocol[]> {
  const res = await fetch(`${API_BASE}/api/trial-protocols`);
  if (!res.ok) throw new Error(await res.text());
  return res.json();
}
