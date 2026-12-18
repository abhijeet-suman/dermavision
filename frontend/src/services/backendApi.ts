import {
  AdaptiveStepRequest,
  AdaptiveStepResponse,
  AuthUser,
  DashboardSummary,
  DiseaseKnowledge,
  FacilityItem,
  PdfReportItem,
  SkinAssessmentRecord,
  SymptomQuestionsResponse,
  WoundRecord,
} from '../types/dermavision';

export const API_BASE_URL = (
  import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000'
).replace(/\/+$/, '');

const TOKEN_KEY = 'dermavision_access_token';

export function getStoredToken(): string | null {
  return localStorage.getItem(TOKEN_KEY);
}

export function setStoredToken(token: string | null): void {
  if (token) localStorage.setItem(TOKEN_KEY, token);
  else localStorage.removeItem(TOKEN_KEY);
}

async function apiFetch<T>(path: string, options: RequestInit = {}): Promise<T> {
  const token = getStoredToken();
  const headers = new Headers(options.headers || {});
  if (token && !headers.has('Authorization')) {
    headers.set('Authorization', `Bearer ${token}`);
  }
  if (!(options.body instanceof FormData) && !headers.has('Content-Type') && options.body) {
    headers.set('Content-Type', 'application/json');
  }

  const res = await fetch(`${API_BASE_URL}${path}`, {
    ...options,
    headers,
  });

  if (!res.ok) {
    let msg = `Request failed (HTTP ${res.status})`;
    try {
      const errData = await res.json();
      if (typeof errData.detail === 'string') {
        msg = errData.detail;
      } else if (Array.isArray(errData.detail) && errData.detail[0]?.msg) {
        msg = errData.detail[0].msg;
      }
    } catch {
      // ignore non-json
    }
    throw new Error(msg);
  }

  return (await res.json()) as T;
}

export async function fetchAuthorizedBlobUrl(relativePath: string): Promise<string> {
  const token = getStoredToken();
  const res = await fetch(`${API_BASE_URL}${relativePath}`, {
    headers: token ? { Authorization: `Bearer ${token}` } : {},
  });
  if (!res.ok) throw new Error('Unable to load protected file.');
  const blob = await res.blob();
  return URL.createObjectURL(blob);
}

export async function downloadAuthorizedPdf(relativePath: string, fileName: string): Promise<void> {
  const url = await fetchAuthorizedBlobUrl(relativePath);
  const a = document.createElement('a');
  a.href = url;
  a.download = fileName;
  document.body.appendChild(a);
  a.click();
  a.remove();
  setTimeout(() => URL.revokeObjectURL(url), 4000);
}

// Auth & Profile
export async function registerUser(payload: {
  full_name: string;
  phone: string;
  email: string;
  password: string;
  confirm_password: string;
  consent_photo_storage: boolean;
}) {
  return apiFetch<{ access_token: string; user: AuthUser }>('/api/auth/register', {
    method: 'POST',
    body: JSON.stringify(payload),
  });
}

export async function loginUser(payload: { email: string; password: string }) {
  return apiFetch<{ access_token: string; user: AuthUser }>('/api/auth/login', {
    method: 'POST',
    body: JSON.stringify(payload),
  });
}

export async function logoutUser() {
  return apiFetch<{ message: string }>('/api/auth/logout', { method: 'POST' });
}

export async function requestPasswordReset(email: string) {
  return apiFetch<{ message: string; dev_reset_token?: string; note?: string }>(
    '/api/auth/forgot-password',
    {
      method: 'POST',
      body: JSON.stringify({ email }),
    }
  );
}

export async function confirmPasswordReset(payload: {
  email: string;
  token: string;
  new_password: string;
}) {
  return apiFetch<{ message: string }>('/api/auth/reset-password', {
    method: 'POST',
    body: JSON.stringify(payload),
  });
}

export async function fetchMe() {
  return apiFetch<AuthUser>('/api/profile/me');
}

export async function updateProfile(payload: {
  full_name?: string;
  age?: number | null;
  date_of_birth?: string | null;
  locality: string;
  city: string;
  state: string;
  pin_code: string;
  allergies?: string;
  skin_notes?: string;
}) {
  return apiFetch<AuthUser>('/api/profile/me', {
    method: 'PUT',
    body: JSON.stringify(payload),
  });
}

export async function deleteAccount() {
  return apiFetch<{ message: string }>('/api/profile/me', { method: 'DELETE' });
}

// Assessments & Dashboard
export async function createAssessment(formData: FormData) {
  return apiFetch<SkinAssessmentRecord>('/api/assessments', {
    method: 'POST',
    body: formData,
  });
}

export async function updateAssessmentSymptoms(
  assessmentId: number,
  payload: Record<string, unknown>,
) {
  return apiFetch<SkinAssessmentRecord>(`/api/assessments/${assessmentId}/symptoms`, {
    method: 'PATCH',
    body: JSON.stringify(payload),
  });
}

export async function fetchAssessments() {
  return apiFetch<SkinAssessmentRecord[]>('/api/assessments');
}

export async function deleteAssessment(id: number) {
  return apiFetch<{ message: string }>(`/api/assessments/${id}`, { method: 'DELETE' });
}

export async function fetchDashboardSummary() {
  return apiFetch<DashboardSummary>('/api/dashboard/summary');
}

export async function submitFeedback(payload: {
  assessment_id?: number;
  rating: number;
  helpful: boolean;
  comments?: string;
}) {
  return apiFetch<{ message: string }>('/api/feedback', {
    method: 'POST',
    body: JSON.stringify(payload),
  });
}

// Knowledge Base
export async function fetchAllKnowledge() {
  return apiFetch<DiseaseKnowledge[]>('/api/knowledge/conditions');
}

export async function fetchConditionKnowledge(name?: string) {
  const qs = name ? `?name=${encodeURIComponent(name)}` : '';
  return apiFetch<DiseaseKnowledge>(`/api/knowledge/condition${qs}`);
}

// Wounds
export async function fetchDiseaseSymptomQuestions(candidateLabels: string[]) {
  return apiFetch<SymptomQuestionsResponse>('/api/knowledge/symptom-questions', {
    method: 'POST',
    body: JSON.stringify({ candidate_labels: candidateLabels.slice(0, 5) }),
  });
}

export async function fetchAdaptiveStep(payload: AdaptiveStepRequest) {
  return apiFetch<AdaptiveStepResponse>('/api/knowledge/adaptive-step', {
    method: 'POST',
    body: JSON.stringify(payload),
  });
}

export async function fetchWounds() {
  return apiFetch<WoundRecord[]>('/api/wounds');
}

export async function createWound(formData: FormData) {
  return apiFetch<WoundRecord>('/api/wounds', {
    method: 'POST',
    body: formData,
  });
}

export async function addWoundEntry(woundId: number, formData: FormData) {
  return apiFetch<WoundRecord>(`/api/wounds/${woundId}/entries`, {
    method: 'POST',
    body: formData,
  });
}

export async function deleteWound(woundId: number) {
  return apiFetch<{ message: string }>(`/api/wounds/${woundId}`, { method: 'DELETE' });
}

export async function deleteWoundEntry(woundId: number, woundImageId: number) {
  return apiFetch<WoundRecord>(`/api/wounds/${woundId}/entries/${woundImageId}`, {
    method: 'DELETE',
  });
}

export interface CoinScaleDetectionResult {
  detected: boolean;
  coin_type: string;
  coin_diameter_cm: number;
  pixels_per_cm: number | null;
  cx: number | null;
  cy: number | null;
  radius_px: number | null;
  image_width: number;
  image_height: number;
  wound_masked: boolean;
  message: string;
}

export async function detectWoundScale(file: File, coinType: string) {
  const fd = new FormData();
  fd.append('coin_type', coinType);
  fd.append('file', file);
  return apiFetch<CoinScaleDetectionResult>('/api/wounds/detect-scale', {
    method: 'POST',
    body: fd,
  });
}

export async function askKnowledgeAI(query: string, mode: 'treatment' | 'remedies' = 'treatment') {
  return apiFetch<{
    found: boolean;
    llm_configured: boolean;
    answer: string;
    citations: Array<{
      title: string;
      source_name: string;
      source_url: string;
      last_reviewed?: string | null;
    }>;
  }>('/api/knowledge/ask', {
    method: 'POST',
    body: JSON.stringify({ query, mode }),
  });
}

// Nearby Doctors
export async function fetchNearbyDoctors(params: {
  lat?: number;
  lon?: number;
  query?: string;
  radius_meters?: number;
}) {
  const sp = new URLSearchParams();
  if (params.lat !== undefined && params.lon !== undefined) {
    sp.set('lat', String(params.lat));
    sp.set('lon', String(params.lon));
  }
  if (params.query) sp.set('query', params.query);
  if (params.radius_meters) sp.set('radius_meters', String(params.radius_meters));

  return apiFetch<{
    search_center: { lat: number; lon: number; label: string };
    provider: string;
    count: number;
    facilities: FacilityItem[];
  }>(`/api/doctors/nearby?${sp.toString()}`);
}

// Reports
export async function fetchReports() {
  return apiFetch<PdfReportItem[]>('/api/reports');
}

export async function generateBackendReport(payload: {
  assessment_id?: number;
  wound_id?: number;
  title?: string;
}) {
  return apiFetch<PdfReportItem>('/api/reports/generate', {
    method: 'POST',
    body: JSON.stringify(payload),
  });
}

export async function deleteReport(id: number) {
  return apiFetch<{ message: string }>(`/api/reports/${id}`, { method: 'DELETE' });
}

// System Health
export async function fetchSystemHealth() {
  return apiFetch<{
    status: string;
    app: string;
    skin_classifier: { loaded: boolean; model_name: string; device: string; classes_count: number; error: string | null };
    wound_segmentation: { loaded: boolean; model_name?: string; device: string; classes_count?: number; error: string | null };
    maps_provider: string;
  }>('/health');
}
