import re
from datetime import datetime
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, EmailStr, Field, field_validator


def validate_phone_format(phone: str) -> str:
    cleaned = re.sub(r"[\s\-()]+", "", phone.strip())
    if not re.match(r"^\+?\d{10,15}$", cleaned):
        raise ValueError("Phone number must contain 10 to 15 digits (optional leading +).")
    return cleaned


class RegisterRequest(BaseModel):
    full_name: str = Field(..., min_length=2, max_length=120)
    phone: str = Field(..., min_length=10, max_length=32)
    email: EmailStr
    password: str = Field(..., min_length=8, max_length=128)
    confirm_password: str = Field(..., min_length=8, max_length=128)
    consent_photo_storage: bool = Field(...)

    @field_validator("phone")
    @classmethod
    def check_phone(cls, v: str) -> str:
        return validate_phone_format(v)

    @field_validator("confirm_password")
    @classmethod
    def passwords_match(cls, v: str, info) -> str:
        pw = info.data.get("password")
        if pw and v != pw:
            raise ValueError("Passwords do not match.")
        return v

    @field_validator("consent_photo_storage")
    @classmethod
    def check_consent(cls, v: bool) -> bool:
        if not v:
            raise ValueError("Informed consent is required before creating an account and storing health data.")
        return v


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(..., min_length=1)


class ForgotPasswordRequest(BaseModel):
    email: EmailStr


class ResetPasswordRequest(BaseModel):
    email: EmailStr
    token: str = Field(..., min_length=8)
    new_password: str = Field(..., min_length=8, max_length=128)


class ProfileUpdateRequest(BaseModel):
    full_name: Optional[str] = Field(None, min_length=2, max_length=120)
    age: Optional[int] = Field(None, ge=1, le=120)
    date_of_birth: Optional[str] = Field(None, max_length=20)
    locality: str = Field(..., min_length=2, max_length=150)
    city: str = Field(..., min_length=2, max_length=120)
    state: str = Field(..., min_length=2, max_length=120)
    pin_code: str = Field(..., min_length=4, max_length=12)
    allergies: Optional[str] = ""
    skin_notes: Optional[str] = ""

    @field_validator("pin_code")
    @classmethod
    def check_pin(cls, v: str) -> str:
        cleaned = v.strip()
        if not re.match(r"^[A-Za-z0-9\-\s]{4,12}$", cleaned):
            raise ValueError("Please enter a valid PIN / postal code.")
        return cleaned


class UserProfileOut(BaseModel):
    age: Optional[int] = None
    date_of_birth: Optional[str] = None
    locality: Optional[str] = None
    city: Optional[str] = None
    state: Optional[str] = None
    pin_code: Optional[str] = None
    allergies: Optional[str] = None
    skin_notes: Optional[str] = None
    onboarding_completed: bool = False
    first_assessment_completed: bool = False


class UserOut(BaseModel):
    id: int
    full_name: str
    email: str
    phone: str
    email_verified: bool
    phone_verified: bool
    consent_photo_storage: bool
    profile: UserProfileOut


class AuthResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut


class PredictionAlternative(BaseModel):
    condition: str
    category: Optional[str] = None
    confidence: float


class AnalysisResultOut(BaseModel):
    id: int
    model_name: str
    model_status: str
    predicted_category: Optional[str] = None
    predicted_condition: Optional[str] = None
    confidence_score: Optional[float] = None
    alternative_predictions: List[PredictionAlternative] = []
    limitations_note: str
    requires_urgent_care: bool


class SymptomOut(BaseModel):
    itching: Optional[str] = None
    pain: Optional[str] = None
    redness_swelling: Optional[str] = None
    discharge: Optional[str] = None
    dry_scaly: Optional[str] = None
    blisters: Optional[str] = None
    size_increase: Optional[str] = None
    colour_change: Optional[str] = None
    recurrent: Optional[str] = None
    triggers: Optional[str] = None
    other_symptoms: Optional[str] = None
    conditional_answers: Dict[str, Any] = {}


class CandidateAlignmentOut(BaseModel):
    condition_label: str
    role: str
    supported: bool
    condition_name: Optional[str] = None
    alignment_status: str
    yes_count: int = 0
    no_count: int = 0
    ignored_count: int = 0


class ImageSymptomAlignmentOut(BaseModel):
    alignment_status: str
    summary: str
    primary_supported: bool
    candidates: List[CandidateAlignmentOut] = []
    medical_warnings: List[str] = []
    uncertainty_note: str


class AssessmentOut(BaseModel):
    id: int
    concern_category: str
    body_part: Optional[str] = None
    duration: Optional[str] = None
    is_first_assessment: bool
    status: str
    image_id: Optional[int] = None
    image_url: Optional[str] = None
    created_at: datetime
    symptoms: Optional[SymptomOut] = None
    analysis_result: Optional[AnalysisResultOut] = None
    alignment: Optional[ImageSymptomAlignmentOut] = None


class WoundMeasurementOut(BaseModel):
    area_cm2: Optional[float] = None
    area_pixels: Optional[int] = None
    mask_coverage_pct: Optional[float] = None
    tissue_breakdown: List[Dict[str, Any]] = []
    is_calibrated: bool
    calibration_note: Optional[str] = None
    segmentation_model_status: str


class WoundImageOut(BaseModel):
    id: int
    image_url: str
    overlay_url: Optional[str] = None
    is_baseline: bool
    captured_date: str
    pain_reported: bool
    redness_reported: bool
    swelling_reported: bool
    discharge_reported: bool
    notes: Optional[str] = None
    measurement: Optional[WoundMeasurementOut] = None


class WoundRecordOut(BaseModel):
    id: int
    wound_uid: str
    title: str
    wound_type: str
    body_location: str
    status: str
    created_at: datetime
    updated_at: datetime
    images: List[WoundImageOut] = []


class CoinScaleDetectionOut(BaseModel):
    detected: bool
    coin_type: str
    coin_diameter_cm: float
    pixels_per_cm: Optional[float] = None
    cx: Optional[float] = None
    cy: Optional[float] = None
    radius_px: Optional[float] = None
    image_width: int
    image_height: int
    wound_masked: bool = False
    message: str


class FeedbackCreateRequest(BaseModel):
    assessment_id: Optional[int] = None
    rating: int = Field(..., ge=1, le=5)
    helpful: bool = True
    comments: Optional[str] = None


class GenerateReportRequest(BaseModel):
    assessment_id: Optional[int] = None
    wound_id: Optional[int] = None
    title: Optional[str] = None


class PdfReportOut(BaseModel):
    id: int
    report_uid: str
    title: str
    assessment_id: Optional[int] = None
    wound_id: Optional[int] = None
    download_url: str
    created_at: datetime


class SymptomQuestionItem(BaseModel):
    id: str
    prompt: str
    answer_type: str
    options: List[str]
    is_red_flag: bool


class ConditionSymptomQuestionsOut(BaseModel):
    condition_slug: str
    condition_name: str
    matched_labels: List[str]
    warning_signs: List[str]
    questions: List[SymptomQuestionItem]
    source_name: str
    source_url: str
    review_status: str
    last_reviewed: str


class SymptomQuestionsRequest(BaseModel):
    candidate_labels: List[str] = Field(..., min_length=1, max_length=5)

    @field_validator("candidate_labels")
    @classmethod
    def validate_labels(cls, v: List[str]) -> List[str]:
        cleaned = [item.strip() for item in v if isinstance(item, str) and item.strip()]
        if not cleaned:
            raise ValueError("At least one non-empty candidate label is required.")
        return cleaned


class SymptomQuestionsResponse(BaseModel):
    supported_conditions: List[ConditionSymptomQuestionsOut]
    unsupported_labels: List[str]
    has_red_flag_questions: bool


class AdaptiveCandidateIn(BaseModel):
    condition: str = Field(..., min_length=1)
    score: float = Field(0.0, ge=0.0)


class AdaptiveAnswerIn(BaseModel):
    question_id: str = Field(..., min_length=1)
    answer: str = Field(..., min_length=1)


class AdaptiveStepRequest(BaseModel):
    candidates: List[AdaptiveCandidateIn] = Field(..., min_length=1, max_length=5)
    answers: List[AdaptiveAnswerIn] = []
    body_part: Optional[str] = None
    duration: Optional[str] = None
    max_questions: int = Field(15, ge=1, le=20)
    min_answers: int = Field(5, ge=1, le=15)


class AdaptiveCandidateRankOut(BaseModel):
    condition: str
    condition_name: Optional[str] = None
    supported: bool
    relative_weight: float
    supporting_question_ids: List[str] = []
    conflicting_question_ids: List[str] = []


class AdaptiveStepResponse(BaseModel):
    next_question: Optional[SymptomQuestionItem] = None
    ranked_candidates: List[AdaptiveCandidateRankOut] = []
    questions_asked: int
    questions_answered: int
    max_questions: int
    is_complete: bool
    stop_reason: Optional[str] = None
    knowledge_coverage: str
    safety_warnings: List[str] = []
    reported_red_flags: List[str] = []
    candidate_watch_warnings: List[str] = []
