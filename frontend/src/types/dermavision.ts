export type AppView =
  | 'welcome'
  | 'login'
  | 'register'
  | 'forgot-password'
  | 'onboarding'
  | 'first-assessment'
  | 'dashboard'
  | 'skin-assessment'
  | 'assessment-results'
  | 'wound-tracking'
  | 'treatment-care'
  | 'natural-remedies'
  | 'find-doctors'
  | 'my-reports'
  | 'profile-settings';

export type NavSection =
  | 'dashboard'
  | 'skin-assessment'
  | 'wound-tracking'
  | 'treatment-care'
  | 'natural-remedies'
  | 'find-doctors'
  | 'my-reports'
  | 'profile-settings';

export interface UserProfile {
  age: number | null;
  date_of_birth: string | null;
  locality: string | null;
  city: string | null;
  state: string | null;
  pin_code: string | null;
  allergies: string | null;
  skin_notes: string | null;
  onboarding_completed: boolean;
  first_assessment_completed: boolean;
}

export interface AuthUser {
  id: number;
  full_name: string;
  email: string;
  phone: string;
  email_verified: boolean;
  phone_verified: boolean;
  consent_photo_storage: boolean;
  profile: UserProfile;
}

export interface PredictionAlternative {
  condition: string;
  category?: string | null;
  confidence: number;
}

export interface AnalysisResult {
  id: number;
  model_name: string;
  model_status: 'classified' | 'inconclusive' | 'model_unavailable' | 'no_image';
  predicted_category: string | null;
  predicted_condition: string | null;
  confidence_score: number | null;
  alternative_predictions: PredictionAlternative[];
  limitations_note: string;
  requires_urgent_care: boolean;
}

export interface AssessmentSymptoms {
  itching?: string | null;
  pain?: string | null;
  redness_swelling?: string | null;
  discharge?: string | null;
  dry_scaly?: string | null;
  blisters?: string | null;
  size_increase?: string | null;
  colour_change?: string | null;
  recurrent?: string | null;
  triggers?: string | null;
  other_symptoms?: string | null;
  conditional_answers: Record<string, string>;
}

export interface CandidateAlignment {
  condition_label: string;
  role: string;
  supported: boolean;
  condition_name?: string | null;
  alignment_status: string;
  yes_count: number;
  no_count: number;
  ignored_count: number;
}

export interface ImageSymptomAlignment {
  alignment_status: 'consistent' | 'mixed' | 'conflicting' | 'insufficient_information';
  summary: string;
  primary_supported: boolean;
  candidates: CandidateAlignment[];
  medical_warnings: string[];
  uncertainty_note: string;
}

export interface SkinAssessmentRecord {
  id: number;
  concern_category: string;
  body_part: string | null;
  duration: string | null;
  is_first_assessment: boolean;
  status: string;
  image_id: number | null;
  image_url: string | null;
  created_at: string;
  symptoms: AssessmentSymptoms | null;
  analysis_result: AnalysisResult | null;
  alignment?: ImageSymptomAlignment | null;
}

export interface TissueBreakdownItem {
  class_id: number;
  name: string;
  hex: string;
  pixels: number;
  pct_of_image: number;
}

export interface WoundMeasurement {
  area_cm2: number | null;
  area_pixels: number | null;
  mask_coverage_pct: number | null;
  tissue_breakdown?: TissueBreakdownItem[];
  is_calibrated: boolean;
  calibration_note: string | null;
  segmentation_model_status: string;
}

export interface WoundImageEntry {
  id: number;
  image_url: string;
  overlay_url: string | null;
  is_baseline: boolean;
  captured_date: string;
  pain_reported: boolean;
  redness_reported: boolean;
  swelling_reported: boolean;
  discharge_reported: boolean;
  notes: string | null;
  measurement: WoundMeasurement | null;
}

export interface WoundRecord {
  id: number;
  wound_uid: string;
  title: string;
  wound_type: string;
  body_location: string;
  status: string;
  created_at: string;
  updated_at: string;
  images: WoundImageEntry[];
}

export interface TreatmentInfo {
  general_treatment_options: string[];
  basic_skincare: string[];
  things_to_avoid: string[];
  when_professional_needed: string[];
  urgent_warnings: string[];
  clinical_disclaimer: string;
  source_name: string;
  source_url: string;
}

export interface NaturalRemedyInfo {
  id: number;
  remedy_name: string;
  helps_with: string;
  general_usage: string;
  evidence_level: string;
  irritation_allergy_risks: string;
  who_should_avoid: string;
  when_to_seek_medical_attention: string;
  is_appropriate: boolean;
  unavailable_reason: string | null;
  source_name: string;
  source_url: string;
}

export interface DiseaseKnowledge {
  id: number;
  slug: string;
  name: string;
  aliases?: string[];
  category: string;
  overview: string;
  common_symptoms: string[];
  warning_signs: string[];
  when_to_consult: string[];
  is_cancer_or_precancerous: boolean;
  source_name: string;
  source_url: string;
  last_reviewed: string;
  remedy_safety?: {
    safety_blocked: boolean;
    safety_level: string;
    message?: string | null;
  };
  treatment: TreatmentInfo | null;
  remedies: NaturalRemedyInfo[];
}

export interface FacilityItem {
  external_id: string;
  name: string;
  facility_type: string;
  specialisation: string;
  address: string;
  distance_km: number;
  phone: string | null;
  website: string | null;
  lat: number;
  lon: number;
  source: string;
}

export interface PdfReportItem {
  id: number;
  report_uid: string;
  title: string;
  assessment_id: number | null;
  wound_id: number | null;
  download_url: string;
  created_at: string;
}

export type BodySide = 'front' | 'back';

export interface BodyRegionDef {
  id: string;
  label: string;
  side: BodySide;
  keywords?: string[];
  svgTargetId?: string;
}

export type SymptomFollowUpGroup =
  | 'acne'
  | 'eczema'
  | 'fungal'
  | 'pigmentary'
  | 'suspicious_lesion';

export interface SymptomQuestion {
  id: string;
  question: string;
  kind: 'choice' | 'select';
  options: string[];
  category: 'general' | 'conditional';
  followUpGroup?: SymptomFollowUpGroup;
  clinicalFeatureTag: string;
  isRedFlagWhenYes?: boolean;
  helpText?: string;
}

export interface DashboardSummary {
  total_assessments: number;
  active_wounds: number;
  total_wounds: number;
  total_reports: number;
  recent_assessments: SkinAssessmentRecord[];
  recent_reports: PdfReportItem[];
}

export interface DiseaseSymptomQuestionItem {
  id: string;
  prompt: string;
  answer_type: string;
  options: string[];
  is_red_flag: boolean;
}

export interface ConditionSymptomQuestions {
  condition_slug: string;
  condition_name: string;
  matched_labels: string[];
  warning_signs: string[];
  questions: DiseaseSymptomQuestionItem[];
  source_name: string;
  source_url: string;
  review_status: string;
  last_reviewed: string;
}

export interface SymptomQuestionsResponse {
  supported_conditions: ConditionSymptomQuestions[];
  unsupported_labels: string[];
  has_red_flag_questions: boolean;
}

export interface AdaptiveCandidateIn {
  condition: string;
  score: number;
}

export interface AdaptiveAnswerIn {
  question_id: string;
  answer: 'Yes' | 'No' | 'Not sure' | 'Skip';
}

export interface AdaptiveStepRequest {
  candidates: AdaptiveCandidateIn[];
  answers: AdaptiveAnswerIn[];
  body_part?: string;
  duration?: string;
  max_questions?: number;
  min_answers?: number;
}

export interface AdaptiveCandidateRankOut {
  condition: string;
  condition_name?: string | null;
  supported: boolean;
  relative_weight: number;
  supporting_question_ids: string[];
  conflicting_question_ids: string[];
}

export interface AdaptiveQuestionOut {
  id: string;
  prompt: string;
  answer_type?: string;
  options?: string[];
  is_red_flag: boolean;
}

export interface AdaptiveStepResponse {
  next_question: AdaptiveQuestionOut | null;
  ranked_candidates: AdaptiveCandidateRankOut[];
  questions_asked: number;
  questions_answered: number;
  max_questions: number;
  is_complete: boolean;
  stop_reason?: string | null;
  knowledge_coverage: 'sufficient' | 'partial' | 'insufficient';
  safety_warnings: string[];
  reported_red_flags?: string[];
  candidate_watch_warnings?: string[];
}
